#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/workbench
cat > 'locate.py' <<'ORACLE_MODULE'
from pathlib import Path, PurePosixPath


def entry(root, name):
    rel = PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    target = root
    for part in rel.parts:
        target = target / part
        if target.is_symlink():
            return None
    return target if target.is_file() else None
ORACLE_MODULE
cat > 'syntax.py' <<'ORACLE_MODULE'
import ast
from pathlib import PurePosixPath


def text(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = text(node.left)
        right = text(node.right)
        if left is not None and right is not None:
            return left + right
    return None


def name(node):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        return node.func.id
    return None


def executable(node):
    if name(node) == "command" and node.args:
        target = text(node.args[0])
        if target:
            return PurePosixPath(target).name
    return None
ORACLE_MODULE
cat > 'policy.py' <<'ORACLE_MODULE'
import ast
import re
from syntax import name, text, executable


def classify(node):
    kind = name(node)
    if kind is None:
        return
    args = node.args
    first = text(args[0]) if args else None
    program = executable(node)
    if program in ("bash", "sh") and any(text(arg) == "-c" for arg in args[1:]):
        yield "dynamic-shell"
    if program in ("sudo", "pkexec"):
        yield "privileged-helper"
    if kind == "pipe" and len(args) == 2:
        if executable(args[0]) in ("curl", "wget") and executable(args[1]) in (
            "sh",
            "bash",
        ):
            yield "network-shell"
    if kind == "container" and (
        not first or not re.fullmatch(r".+@sha256:[0-9a-f]{64}", first)
    ):
        yield "floating-image"
    if (
        kind == "setting"
        and first in ("access_token", "api_key")
        and len(args) == 2
        and text(args[1])
    ):
        yield "embedded-token"


def inspect(source):
    tree = ast.parse(source)
    for node in ast.walk(tree):
        for rule in classify(node):
            yield node.lineno, rule
ORACLE_MODULE
cat > 'catalog.py' <<'ORACLE_MODULE'
"""Expand named hook bundles without running any community code."""

from pathlib import Path


def expand(request, state):
    root = request.get("root", Path(__file__).parent / "corpus")
    if not Path(root).is_dir():
        raise ValueError("missing catalog")
    return dict(request, root=root)


def resolve(manifest):
    groups = manifest.get("groups", {})
    if not isinstance(groups, dict):
        raise ValueError("invalid bundle directory")
    entries = manifest["entryPoints"]
    if not isinstance(entries, list):
        raise ValueError("invalid entry point list")

    # Track only the active expansion path. Multiple groups may share a hook.
    active = set()
    seen = set()
    out = []
    stack = [(False, entry) for entry in reversed(entries)]
    while stack:
        closing, value = stack.pop()
        if closing:
            active.remove(value)
            continue
        if isinstance(value, str):
            if value not in seen:
                seen.add(value)
                out.append(value)
            continue
        if not isinstance(value, dict) or set(value) != {"group"}:
            raise ValueError("invalid hook reference")
        key = value["group"]
        if not isinstance(key, str) or key in active:
            raise ValueError("cyclic hook group")
        children = groups.get(key)
        if not isinstance(children, list):
            raise ValueError("unknown hook group")
        active.add(key)
        stack.append((True, key))
        for child in reversed(children):
            stack.append((False, child))
    return out


def manifest_entries(manifest):
    try:
        return resolve(manifest), False
    except ValueError:
        return [], True
ORACLE_MODULE
