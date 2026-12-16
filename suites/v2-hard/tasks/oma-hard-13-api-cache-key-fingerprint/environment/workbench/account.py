import hashlib
import json
from wire import string


def identity(request):
    provider = string(request, "provider")
    account = string(request, "account")
    key = string(request, "key")
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return json.dumps([provider, account], separators=(",", ":"))


def window(request):
    now = request["now"]
    ttl = request["ttl"]
    if type(now) is not int or type(ttl) is not int or ttl < 0:
        raise ValueError("invalid clock")
    return now, ttl


def fresh(entry, now, ttl):
    return entry is not None and entry["at"] <= now < entry["at"] + ttl
