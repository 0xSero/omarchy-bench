from datetime import datetime


def timestamp(key):
    return datetime.strptime(key, "%Y-%m-%dT%H:%M:%SZ")


def retention(keys, limits):
    if len(limits) != 3 or min(limits) < 0:
        raise ValueError("invalid retention")
    seen = set()
    latest = sorted(keys, reverse=True)
    for count, bucket in zip(limits, ("%Y-%m-%dT%H", "%Y-%m-%d", "%Y-%W")):
        representatives = {}
        for key in latest[:count]:
            label = timestamp(key).strftime(bucket)
            representatives.setdefault(label, key)
        seen.update(representatives.values())
    return seen
