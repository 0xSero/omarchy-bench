#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/workbench
cat > 'identity.py' <<'ORACLE_MODULE'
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
        and baseline["policy"] == policy["version"]
        and baseline["mode"] == policy["mode"]
        and type(baseline["scannedAt"]) is int
    )
ORACLE_MODULE
cat > 'reviews.py' <<'ORACLE_MODULE'
from identity import fields
from wire import strings


def accepted(baseline, review, events):
    if baseline["mode"] != "selective" or baseline["outcome"] != "review-required":
        return False
    if strings(baseline["findings"]) or not strings(baseline["capabilities"]):
        return False
    if fields(review) != fields(baseline):
        return False
    relevant = [e for e in events if e.get("id") == review["eventId"]]
    if len(relevant) != 1:
        return False
    event = relevant[0]
    return (
        isinstance(review["eventId"], str)
        and bool(review["eventId"])
        and isinstance(review["reviewer"], str)
        and bool(review["reviewer"])
        and event["label"] == "maintainer-verified"
        and event["repo"] == baseline["repo"]
        and event["actor"] == review["reviewer"]
        and event["write"] is True
        and event["revoked"] is False
        and event["at"] == review["requestedAt"]
        and all(
            type(t) is int
            for t in (event["at"], review["requestedAt"], review["reviewedAt"])
        )
        and baseline["scannedAt"] < event["at"] <= review["reviewedAt"]
    )
ORACLE_MODULE
cat > 'projection.py' <<'ORACLE_MODULE'
from identity import current, fields
from reviews import accepted


def evidence(source, policy, events):
    baseline = source["baseline"]
    if not current(source, baseline, policy):
        return "none"
    identity = fields(baseline)
    outcome, findings, capabilities = identity[-3:]
    if outcome == "passed" and not findings and not capabilities:
        return "automatic"
    if accepted(baseline, source["review"], events):
        return "maintainer-reviewed"
    return "none"


def project(source, policy, events):
    if not isinstance(source, dict):
        source = {}
    try:
        method = evidence(source, policy, events)
    except (ValueError, KeyError, TypeError, AttributeError):
        method = "none"
    observed = source.get("upstreamObservedCommit")
    listed = source.get("listingValidatedCommit")
    if method == "none":
        status = "Unverified"
    elif observed is not None and observed != listed:
        status = "Update unverified"
    else:
        status = "Snapshot verified"
    return {
        "id": source.get("id"),
        "snapshot": method,
        "status": status,
        "visible": status == "Snapshot verified" and observed == listed,
    }
ORACLE_MODULE
cat > 'catalog.py' <<'ORACLE_MODULE'
"""Join the normalized catalog export used by the nightly marketplace build."""

from wire import strings


def index(records):
    found = {}
    for item in records:
        repo = item["repo"]
        if not isinstance(repo, str) or not repo or repo in found:
            raise ValueError("ambiguous repository")
        found[repo] = item
    return found


def observed(checks):
    latest = {}
    for check in checks:
        repo = check["repo"]
        seq = check["sequence"]
        if type(seq) is not int:
            raise ValueError("invalid catalog sequence")
        previous = latest.get(repo)
        if previous is None or seq > previous[0]:
            latest[repo] = (seq, {check["commit"]})
        elif seq == previous[0]:
            previous[1].add(check["commit"])
    for repo, (seq, commits) in latest.items():
        if len(commits) != 1:
            raise ValueError("ambiguous catalog observation")
    return {repo: next(iter(pair[1])) for repo, pair in latest.items()}


def expand(request, state):
    if "export" not in request:
        return request
    export = request["export"]
    registry = index(export["registry"])
    upstream = observed(export["checks"])
    sources = []
    for row in export["cards"]:
        repo = row["repo"]
        plugin = row["id"]
        record = registry.get(repo, {})
        source = {
            "id": plugin,
            "repo": repo,
            "upstreamObservedCommit": upstream.get(repo),
        }
        if plugin in strings(record.get("plugins", [])):
            for key in ("plugins", "listingValidatedCommit", "baseline", "review"):
                if key in record:
                    source[key] = record[key]
        sources.append(source)
    return {
        "sources": sources,
        "policy": request["policy"],
        "events": request["events"],
    }
ORACLE_MODULE
