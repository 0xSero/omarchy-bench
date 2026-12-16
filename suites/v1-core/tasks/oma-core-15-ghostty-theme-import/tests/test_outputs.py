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


import shlex


def test_ghostty_directives():
    from collections import defaultdict
    values = defaultdict(list)
    for line in (HOME / ".config/ghostty/config").read_text().splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()].append(value.strip())
    imports = values["config-file"]
    assert len(imports) == 1
    token, = shlex.split(imports[0])
    assert token.startswith("?")
    assert os.path.expanduser(token[1:]) == str(HOME / ".local/state/omarchy/current/theme/ghostty.conf")
    features, = values["shell-integration-features"]
    assert {s.strip() for s in features.split(",")} == {"no-cursor", "ssh-env"}
    assert shlex.split(values["font-family"][-1]) == ["Iosevka"]
    assert float(values["font-size"][-1]) == 13
    assert "ctrl+insert=copy_to_clipboard" in values["keybind"]
