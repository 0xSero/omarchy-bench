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

def test_group_and_positional_overrides():
    config = read_ini(".config/fcitx5/profile")
    assert dict(config["Groups/0"]) == {"Name": "Writing", "Default Layout": "us", "DefaultIM": "pinyin"}
    assert config["GroupOrder"]["0"] == "Writing"
    items = sorted(s for s in config.sections() if s.startswith("Groups/0/Items/"))
    assert items == [f"Groups/0/Items/{i}" for i in range(3)]
    assert [(config[s]["Name"], config[s].get("Layout", "")) for s in items] == [
        ("keyboard-us",""), ("pinyin",""), ("hangul","us")]


def test_shortcuts_and_initial_mode():
    config = read_ini(".config/fcitx5/config")
    assert dict(config["Hotkey/TriggerKeys"]) == {"0": "Hangul", "1": "Zenkaku_Hankaku"}
    assert dict(config["Hotkey/AltTriggerKeys"]) == {"0": "Shift_L"}
    assert not config["Behavior"].getboolean("ActiveByDefault")
