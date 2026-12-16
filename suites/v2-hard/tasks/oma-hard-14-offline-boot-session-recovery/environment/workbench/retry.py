def progress(count=0, deadline=None, status="ready"):
    return {"attempts": count, "next": deadline, "status": status}


def due(previous, now):
    if previous["status"] == "paused":
        return False
    if previous["next"] is None:
        return True
    return now >= previous["next"]


def deferred(previous, response, now, seed):
    count = previous["attempts"] + 1
    if count >= 40:
        return progress(count, None, "paused")
    exponential = 2**count
    jitter = (seed + count) % 3
    minimum = max(0, response.get("retryAfter", 0))
    delay = minimum
    return progress(count, now + delay, "waiting")
