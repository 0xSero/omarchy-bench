from protocol import integer
from projection import output, workspace_list

def append(events, batch):
    if not isinstance(batch, list):
        raise ValueError("expected an event batch")
    for event in batch:
        if not isinstance(event, dict):
            raise ValueError("invalid event record")
        seq = integer(event, "seq", 1)
        if event["kind"] not in ("monitor", "workspaces"):
            raise ValueError("unrecognized compositor event")
        if event["kind"] == "monitor":
            if not isinstance(event.get("name"), str) or type(event.get("connected")) is not bool:
                raise ValueError("invalid monitor identity")
            modes = event.get("modes", [])
            if not isinstance(modes,list) or not all(isinstance(m,str) for m in modes):
                raise ValueError("invalid mode inventory")
        elif not isinstance(event.get("items"),list):
            raise ValueError("invalid workspace inventory")
        events[str(seq)] = event

def replay(events):
    state = {"seq":0, "workspaces":[], "outputs":{}}
    prefs = {}
    for key in sorted(events):
        event = events[key]
        if event["kind"] == "monitor":
            state["outputs"][event["name"]] = output(event, prefs)
        else:
            state["workspaces"] = workspace_list(event["items"])
        state["seq"] = int(key)
    return state
