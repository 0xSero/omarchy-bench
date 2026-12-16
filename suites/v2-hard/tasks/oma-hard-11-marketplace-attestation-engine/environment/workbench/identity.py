import re
from wire import strings


def commit(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{40}", value) is not None


def fields(record):
    return (
        record["repo"],
        tuple(strings(record["plugins"])),
        record["commit"],
        record["policy"],
        record["mode"],
        record["scannedAt"],
        record["outcome"],
        tuple(strings(record["findings"])),
        tuple(strings(record["capabilities"])),
    )


def current(source, baseline, policy):
    return (
        baseline["complete"] is True
        and baseline["error"] is None
        and commit(baseline["commit"])
        and source["listingValidatedCommit"] == baseline["commit"]
        and baseline["repo"] == source["repo"]
        and bool(strings(source["plugins"]))
        and strings(baseline["plugins"]) == strings(source["plugins"])
        and baseline["policy"] is not None
        and type(baseline["scannedAt"]) is int
    )
