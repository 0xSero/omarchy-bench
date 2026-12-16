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

def test_selection_bindings():
    config = read_ini(".config/foot/foot.ini")
    keys = config["key-bindings"]
    assert keys["primary-paste"] == "none"
    assert set(keys["clipboard-paste"].split()) == {"Shift+Insert", "Control+Shift+v", "XF86Paste"}
    assert set(keys["clipboard-copy"].split()) == {"Control+Insert", "Control+Shift+c", "XF86Copy"}
    assert config["main"]["font"] == "Iosevka:size=12" and config["main"]["pad"] == "12x12"
