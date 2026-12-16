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


import hashlib
import tomllib


def test_semantic_prompt_merge():
    cfg = tomllib.loads((HOME / ".config/starship.toml").read_text())
    source = HOME / "Recovery/starship"
    data = {name: tomllib.loads((source / (name + ".toml")).read_text()) for name in ("base", "personal", "refresh")}
    wanted = data["refresh"]
    for section, key in [("directory","truncation_length"), ("git_branch","style"), ("character","success_symbol")]:
        wanted[section][key] = data["personal"][section][key]
    assert cfg == wanted
    assert "$git_status" in cfg["format"]


def test_archived_snapshots():
    hashes = {'Recovery/starship/base.toml': '19d06e41090eae82de762fe90131c4f4f822d0f2fb965a83374b208d20c7abef', 'Recovery/starship/personal.toml': 'f622ec0eac977b3b35593c4d295b527d9b2a74e2929f7fa9bd93d405277e0d85', 'Recovery/starship/refresh.toml': '5c606d61069b0dba821ebc048ba7e61c8ea706a568a755c9afec47e618bd2074'}
    for path, digest in hashes.items():
        assert hashlib.sha256((HOME / path).read_bytes()).hexdigest() == digest
