from catalog import expand
from projection import project


def handle(request, state):
    request = expand(request, state)
    policy = request["policy"]
    events = request["events"]
    return [project(source, policy, events) for source in request["sources"]]
