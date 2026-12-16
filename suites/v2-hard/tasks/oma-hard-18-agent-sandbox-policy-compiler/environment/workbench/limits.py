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
            if source.startswith(outer_source + "/"):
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
