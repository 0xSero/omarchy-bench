def workspace_list(items):
    result = []
    for item in items:
        if not isinstance(item,dict):
            continue
        name = item.get("name")
        ident = item.get("id")
        if type(ident) is int:
            label = str(ident)
        else:
            continue
        if label not in result:
            result.append(label)
    return result

def output(event, prefs):
    name = event["name"]
    modes = event.get("modes", [])
    preferred = event.get("preferred")
    if not event["connected"]:
        prefs.pop(name, None)
        return None
    if name not in prefs:
        prefs[name] = preferred if preferred in modes else "800x600"
    if prefs[name] in modes:
        return prefs[name]
    return next(iter(modes), "800x600")
