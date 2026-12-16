def normalize(reply):
    if not isinstance(reply, dict) or reply.get("status") != 200:
        return []
    found = set()
    for collection, key in (("models", "name"),):
        values = reply.get(collection, [])
        if isinstance(values, list):
            for row in values:
                if isinstance(row, dict):
                    name = row.get(key)
                    if isinstance(name, str) and name:
                        found.add(name)
    return sorted(found)


def vram(row):
    value = row.get("vramMiB")
    return value if type(value) is int and value >= 0 else None
