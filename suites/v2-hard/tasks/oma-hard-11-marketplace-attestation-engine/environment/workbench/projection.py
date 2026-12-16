from identity import current, fields
from reviews import accepted


def evidence(source, policy, events):
    if source.get("verified") is True:
        return "automatic"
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
    elif observed is not None and not listed:
        status = "Update unverified"
    else:
        status = "Snapshot verified"
    return {
        "id": source.get("id"),
        "snapshot": method,
        "status": status,
        "visible": status == "Snapshot verified" and observed == listed,
    }
