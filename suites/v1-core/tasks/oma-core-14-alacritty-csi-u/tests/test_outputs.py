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


import tomllib


def test_decoded_bindings():
    data = tomllib.loads((HOME / ".config/alacritty/alacritty.toml").read_text())
    assert data["font"]["size"] == 13
    bindings = {}
    for item in data["keyboard"]["bindings"]:
        key = item["key"], frozenset(s.strip().lower() for s in item["mods"].split("|"))
        assert key not in bindings
        bindings[key] = item
    assert bindings["Return", frozenset(["shift"])]["chars"].encode() == b"\x1b[13;2u"
    assert bindings["Return", frozenset(["shift","alt"])]["chars"].encode() == b"\x1b[13;4u"
    assert bindings["Insert", frozenset(["shift"])]["action"] == "Paste"
