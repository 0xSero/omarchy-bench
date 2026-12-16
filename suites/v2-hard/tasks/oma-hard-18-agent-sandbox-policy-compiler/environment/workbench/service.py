from limits import expand
from identity import identity
from egress import allowlist
from mounts import bindings
from render import firewall, service_unit, command


def handle(request, state):
    request = expand(request, state)
    name, image = identity(request)
    rules = list(allowlist(request["egress"]))
    mounts = bindings(request["mounts"], name)
    return {
        "nft": firewall(name, rules),
        "unit": service_unit(),
        "argv": command(image, mounts),
    }
