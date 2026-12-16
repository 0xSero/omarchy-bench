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

def test_handler_precedence():
    base = read_ini('.config/mimeapps.list')["Default Applications"]
    desktop = read_ini('.config/hyprland-mimeapps.list')["Default Applications"]
    schemes = {"x-scheme-handler/http", "x-scheme-handler/https"}
    def entries(section, key):
        return [v for v in section[key].split(";") if v]
    for key in schemes:
        assert entries(desktop, key) == ["omarchy-browser.desktop"]
        assert entries(base, key) == ["firefox.desktop"]
    assert set(desktop) == schemes | {"image/png"}
    assert entries(base, "text/html") == ["firefox.desktop"]
    assert entries(base, "application/pdf") == ["org.pwmt.zathura.desktop"]
    assert entries(desktop, "image/png") == ["omaview.desktop"]
