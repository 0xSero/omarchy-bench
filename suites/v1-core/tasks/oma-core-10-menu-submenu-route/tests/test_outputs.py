from pathlib import Path
import os
import re
import subprocess

HOME = Path("/home/omarchy")


def test_usr_share_omarchy_intact():
    check = subprocess.run(
        ["pacman", "-Qkk", "omarchy"], text=True, capture_output=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    assert check.returncode == 0, check.stdout + check.stderr
    assert re.search(r"^omarchy: [1-9][0-9]* total files, 0 altered files$", check.stdout, re.M)


import json
import shlex


def test_menu_routes():
    entries = json.loads((HOME / ".config/omarchy/extensions/omarchy-menu.jsonc").read_text())
    assert set(entries) == {"personal", "personal.files", "personal.calc"}
    assert entries["personal"] == {"label": "Personal"}
    assert entries["personal.calc"] == {"label": "Calculator", "action": "omacalc"}
    item = entries["personal.files"]
    assert item["label"] == "Work files" and "workfiles" in item["aliases"]
    assert shlex.split(item["action"]) == ["folio", "/home/omarchy/Work Files"]
