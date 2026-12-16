SECTIONS = ("left","centerBegin","center","centerEnd","tray","right")

def snapshot(config):
    enabled = config["enabled"]
    sections = config["sections"]
    if not isinstance(enabled,list) or not isinstance(sections,dict):
        raise ValueError("invalid shell config")
    result = {key:list(sections.get(key, [])) for key in SECTIONS}
    return result

def location(sections, widget):
    return next((s for s,ids in sections.items() if widget in ids), None)

def mount(config, widget, target):
    config["enabled"].append(widget)
    config["sections"].setdefault(target, []).append(widget)
