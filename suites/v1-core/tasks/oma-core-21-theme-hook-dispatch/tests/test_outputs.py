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


import shutil


def test_repeated_hook_dispatch(tmp_path):
    hooks = Path(".config/omarchy/hooks/theme-set.d")
    assert (HOME / hooks / "50-notebook").is_file()
    assert not (HOME / hooks / "50-notebook.sample").exists()
    assert (HOME / '.config/omarchy/hooks/theme-set.d/90-audit').read_text() == '#!/usr/bin/env bash\nmkdir -p "$HOME/.local/state/notebook"\nprintf \'%s\\n\' "$1" >> "$HOME/.local/state/notebook/audit"\n'
    shutil.copytree(HOME / hooks, tmp_path / hooks)
    state = tmp_path / ".local/state/notebook"
    names = ["Late Afternoon", "river-blue", "river-blue"]
    for i, name in enumerate(names, 1):
        subprocess.run(["omarchy-hook", "theme-set", name], check=True,
                       env={**os.environ, "HOME": str(tmp_path)})
        assert (state / "theme").read_text() == name + "\n"
        assert (state / "audit").read_text().splitlines() == names[:i]
