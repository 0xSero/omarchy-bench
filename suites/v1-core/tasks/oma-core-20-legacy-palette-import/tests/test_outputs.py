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


def test_palette_mapping():
    folder = HOME / ".config/omarchy/themes/river"
    source = (folder / "alacritty.toml").read_text()
    assert source == '[colors.primary]\nbackground = "#101820"\nforeground = "#f4ede2"\n\n[colors.normal]\nblack = "#171717"\nred = "#b32b31"\ngreen = "#41aa69"\nyellow = "#ddab41"\nblue = "#3589aa"\nmagenta = "#bc66a6"\ncyan = "#46a6a6"\nwhite = "#dddddd"\n\n[colors.bright]\nblue = "#72cdf4"\n\n[colors.selection]\nbackground = "#5b516b"\n'
    old = tomllib.loads(source)["colors"]
    new = tomllib.loads((folder / "colors.toml").read_text())
    names = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
    normal = [old["normal"][key] for key in names]
    bright = [old["bright"].get(key, value) for key, value in zip(names, normal)]
    normal[0], normal[7] = old["primary"]["background"], old["primary"]["foreground"]
    assert [new[f"color{i}"].lower() for i in range(16)] == normal + bright
    assert [new[k].lower() for k in ("background","foreground","accent","selection")] == [
        normal[0], normal[7], normal[4], old["selection"]["background"]]
