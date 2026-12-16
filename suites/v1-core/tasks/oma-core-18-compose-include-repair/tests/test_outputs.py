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


def test_compiled_compose_table():
    config = HOME / ".XCompose"
    assert re.search(r'^\s*include\s+"/usr/share/omarchy/default/xcompose"\s*(?:#.*)?$', config.read_text(), re.M)
    compiled = subprocess.check_output(["xkbcli", "compile-compose", "--locale", "C.UTF-8", config], text=True)
    for sequence, value in [("<Multi_key> <p> <j>", "项目"), ("<Multi_key> <m> <s>", "😄"), ("<dead_acute> <e>", "é")]:
        assert re.search(r"^" + re.escape(sequence) + r'\s*:\s*"' + value + '"', compiled, re.M)
