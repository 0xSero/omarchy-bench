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


def test_readline_effective_bindings():
    user = HOME / ".inputrc"
    assert re.search(r"^\s*\$include\s+/usr/share/omarchy/default/bash/inputrc\s*$", user.read_text(), re.M)
    env = {**os.environ, "HOME": str(HOME), "INPUTRC": str(user), "TERM": "xterm-256color"}
    proc = subprocess.run(["bash", "--noprofile", "--norc", "-ic", "bind -m emacs-standard -p; bind -v"],
                          env=env, text=True, capture_output=True, check=True)
    lines = set(proc.stdout.splitlines())
    for prefix in ("[", "O"):
        for suffix, action in zip("ABCD", ("history-search-backward", "history-search-forward", "forward-char", "backward-char")):
            assert f'"\\e{prefix}{suffix}": {action}' in lines
    assert "set bell-style visible" in lines
