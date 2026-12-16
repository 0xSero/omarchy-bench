import json

def resolve(store, theme, spec, name):
    cache = store.read("icons.json", {})
    bucket = cache.setdefault(theme, {})
    if name not in bucket:
        names = spec["names"]
        bucket[name] = names[name] if name in names else names["default"]
    store.write("icons.json", cache)
    return bucket[name]
