from identity import fields
from wire import strings


def accepted(baseline, review, events):
    if baseline["mode"] != "selective" or baseline["outcome"] != "review-required":
        return False
    if not strings(baseline["capabilities"]):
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
