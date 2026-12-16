import json
import subprocess
from pathlib import Path

def manifest(store, widget):
    catalog = store.read("plugins.json", {})
    folder = Path(catalog[widget])
    if not folder.is_absolute():
        folder = store.path / folder
    data = json.loads((folder/"manifest.json").read_bytes())
    if data["id"] != widget or "bar-widget" not in data["kinds"]:
        raise ValueError("not a registered bar widget")
    return data

def default_section(data):
    return data.get("barWidget", {}).get("defaultSection", "right")
