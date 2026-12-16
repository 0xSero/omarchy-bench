#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/workbench
cat > 'identity.py' <<'ORACLE_MODULE'
import re


COMPONENT = r"[a-z0-9]+(?:[._-][a-z0-9]+)*"
IMAGE = re.compile(rf"{COMPONENT}(?:/{COMPONENT})*@sha256:[a-f0-9]{{64}}")


def identity(manifest):
    if set(manifest) != {"id", "image", "mounts", "egress"}:
        raise ValueError("unexpected policy fields")
    name = manifest["id"]
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", name):
        raise ValueError("invalid id")
    image = manifest["image"]
    if not IMAGE.fullmatch(image):
        raise ValueError("invalid image")
    return name, image
ORACLE_MODULE
cat > 'egress.py' <<'ORACLE_MODULE'
import ipaddress


def allowlist(rows):
    if not isinstance(rows, list):
        raise ValueError("expected rules")
    entries = set()
    for row in rows:
        if set(row) != {"network", "port"}:
            raise ValueError("unknown egress field")
        raw = row["network"]
        if not isinstance(raw, str) or "%" in raw or "/" not in raw:
            raise ValueError("invalid network")
        net = ipaddress.ip_network(raw, strict=True)
        if str(net) != raw or net.prefixlen == 0:
            raise ValueError("invalid network range")
        port = row["port"]
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("invalid port")
        entries.add((net.version, int(net.network_address), net.prefixlen, port))
    for version, address, prefix, port in sorted(entries):
        network = (ipaddress.IPv4Network if version == 4 else ipaddress.IPv6Network)(
            (address, prefix)
        )
        yield ("ip" if version == 4 else "ip6", str(network), port)
ORACLE_MODULE
cat > 'mounts.py' <<'ORACLE_MODULE'
import re


def path_under(path, root):
    if not path.startswith(root + "/"):
        raise ValueError("outside declared root")
    parts = path.split("/")[1:]
    if any(
        not re.fullmatch(r"[A-Za-z0-9._-]+", p)
        or p in (".", "..")
        or p.endswith(".sock")
        for p in parts
    ):
        raise ValueError("invalid mount component")
    return path


def bindings(rows, name):
    if not isinstance(rows, list):
        raise ValueError("expected mounts")
    by_target = {}
    for row in rows:
        if set(row) != {"source", "target"}:
            raise ValueError("invalid mount fields")
        source = path_under(row["source"], "/srv/plugins/" + name + "/data")
        target = path_under(row["target"], "/data")
        if any(
            target == p or target.startswith(p + "/") or p.startswith(target + "/")
            for p in by_target
        ):
            raise ValueError("overlapping targets")
        by_target[target] = source
    return sorted(by_target.items())
ORACLE_MODULE
cat > 'render.py' <<'ORACLE_MODULE'
def firewall(name, rules):
    lines = [
        "table inet plugin_" + name + " {",
        "  chain output {",
        "    type filter hook output priority 0; policy drop;",
    ]
    for family, network, port in rules:
        lines.append(f"    {family} daddr {network} tcp dport {port} accept")
    return "\n".join(lines + ["  }", "}", ""])


def service_unit():
    return "\n".join(
        [
            "[Service]",
            "NoNewPrivileges=yes",
            "ProtectSystem=strict",
            "ProtectHome=yes",
            "PrivateTmp=yes",
            "",
        ]
    )


def command(image, bindings):
    argv = [
        "podman",
        "run",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
    ]
    for target, source in bindings:
        argv.extend(["--volume", source + ":" + target + ":ro"])
    return argv + [image]
ORACLE_MODULE
cat > 'limits.py' <<'ORACLE_MODULE'
"""Compile an optional tenant ceiling into the plugin's requested policy."""

import ipaddress

from egress import allowlist
from mounts import bindings


def inside(network, parent):
    child = ipaddress.ip_network(network)
    outer = ipaddress.ip_network(parent)
    return child.version == outer.version and child.subnet_of(outer)


def permits_networks(requested, ceilings):
    approved = list(allowlist(ceilings))
    for family, network, port in allowlist(requested):
        for outer_family, outer_net, outer_port in approved:
            if family != outer_family:
                continue
            if port == outer_port and inside(network, outer_net):
                break
        else:
            return False
    return True


def permits_bindings(requested, ceilings, plugin):
    allowed = bindings(ceilings, plugin)
    for target, source in bindings(requested, plugin):
        for outer_target, outer_source in allowed:
            if target == outer_target and source == outer_source:
                break
            if not target.startswith(outer_target + "/"):
                continue
            suffix = target[len(outer_target) :]
            if source == outer_source + suffix:
                break
        else:
            return False
    return True


def expand(request, state):
    if "manifest" not in request:
        return request
    if set(request) != {"manifest", "ceiling"}:
        raise ValueError("unexpected envelope")
    manifest = request["manifest"]
    ceiling = request["ceiling"]
    if set(ceiling) != {"mounts", "egress"}:
        raise ValueError("invalid ceiling")
    if not permits_networks(manifest["egress"], ceiling["egress"]):
        raise ValueError("egress outside tenant ceiling")
    if not permits_bindings(manifest["mounts"], ceiling["mounts"], manifest["id"]):
        raise ValueError("bind outside tenant ceiling")
    return manifest
ORACLE_MODULE
