from contextlib import nullcontext
from placement import location, mount, snapshot, SECTIONS
from protocol import text
from registry import default_section, manifest

def handle(store, request):
    op = request["op"]
    if op not in ("compile","enable"):
        raise ValueError("unrecognized registry action")
    with nullcontext():
        config = store.read("shell.json", {"enabled":[],"sections":{}})
        sections = snapshot(config)
        if op == "compile":
            return sections
        widget = text(request,"id")
        data = manifest(store, widget)
        target = request.get("section", default_section(data))
        old = location(sections, widget)
        if widget in config["enabled"]:
            return old
        mount(config,widget,target)
        store.write("shell.json", config)
        return target
