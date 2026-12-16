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
    for i, line in enumerate(source.splitlines(), 1):
        if "sudo" in line or "pkexec" in line:
            yield i, "privileged-helper"
    tree = ast.parse(source)
    for node in [x.value for x in tree.body if isinstance(x, ast.Expr)]:
        for rule in classify(node):
            yield node.lineno, rule
