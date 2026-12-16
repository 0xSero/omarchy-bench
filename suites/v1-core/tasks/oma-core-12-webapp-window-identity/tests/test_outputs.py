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


import configparser


def read_ini(path):
    parser = configparser.ConfigParser(interpolation=None, delimiters=("=",))
    parser.optionxform = str
    parser.read_string((HOME / path).read_text())
    return parser

import shlex


def test_desktop_identity():
    path = '.local/share/applications/Field Map.desktop'
    subprocess.run(["desktop-file-validate", HOME / path], check=True)
    entry = read_ini(path)["Desktop Entry"]
    assert shlex.split(entry["Exec"]) == ["omarchy-launch-webapp", 'https://maps.example.test/trail/view?mode=sat&layer=paths']
    expected = subprocess.check_output(["omarchy-webapp-window-class", 'https://maps.example.test/trail/view?mode=sat&layer=paths'], text=True).strip()
    assert entry["StartupWMClass"] == expected
    assert (entry["Name"], entry["Icon"]) == ("Field Map", "field-map")
    assert entry["Type"] == "Application" and entry.getboolean("Terminal") is False
