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
import tomllib
import pytest


@pytest.mark.parametrize("palette", [
    {"background": "#0a1830", "foreground": "#ddeeff", "accent": "#fa7100"},
    {"background": "#eeeecc", "foreground": "#181c20", "accent": "#1100aa"},
])
def test_packaged_renderer(tmp_path, palette):
    staged = tmp_path / ".local/state/omarchy/current/next-theme"
    staged.mkdir(parents=True)
    template = ".config/omarchy/themed/desk-notes.toml.tpl"
    (tmp_path / template).parent.mkdir(parents=True)
    shutil.copyfile(HOME / template, tmp_path / template)
    colors = {**{f"color{i}": "#444444" for i in range(16)}, **palette}
    (staged / "colors.toml").write_text("".join(f'{k} = "{v}"\n' for k,v in colors.items()))
    subprocess.run(["omarchy-theme-set-templates"], check=True,
                   env={**os.environ, "HOME": str(tmp_path), "OMARCHY_PATH": "/usr/share/omarchy"})
    rendered = tomllib.loads((staged / "desk-notes.toml").read_text())
    assert rendered["editor"]["line_numbers"] is True
    assert rendered["colors"] == dict(paper=palette["background"], ink=palette["foreground"], caret=palette["accent"])
