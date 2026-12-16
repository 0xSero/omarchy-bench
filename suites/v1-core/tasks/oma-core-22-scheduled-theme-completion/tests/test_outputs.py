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


def test_oneshot_retints():
    service = read_ini(".config/systemd/user/evening-palette.service")["Service"]
    assert service["Type"] == "oneshot"
    assert "OMARCHY_THEME_WAIT=1" in shlex.split(service["Environment"])
    assert shlex.split(service["ExecStart"]) == ["/usr/bin/omarchy-theme-set", "tokyo-night"]


def test_daily_catchup():
    timer = read_ini(".config/systemd/user/evening-palette.timer")
    config = timer["Timer"]
    assert config.getboolean("Persistent")
    assert config.get("Unit", "evening-palette.service") == "evening-palette.service"
    assert "timers.target" in timer["Install"]["WantedBy"].split()
    output = subprocess.check_output(
        ["systemd-analyze", "calendar", "--base-time=2030-01-15 18:00:00 UTC", "--iterations=8", config["OnCalendar"]],
        text=True, env={**os.environ, "TZ": "UTC", "LC_ALL": "C"})
    for day in range(15, 23):
        assert f"2030-01-{day} 19:45:00" in output
