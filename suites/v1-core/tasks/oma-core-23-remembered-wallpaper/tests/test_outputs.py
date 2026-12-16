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


def test_wallpaper_resolution():
    current = HOME / ".local/state/omarchy/current"
    asset = HOME / ".config/omarchy/backgrounds/river/02-blue-hour.png"
    assert (current / "theme.name").read_text().strip() == "river"
    assert (current / "background").is_symlink()
    assert (current / "background").resolve(strict=True) == asset
    assert (HOME / ".local/state/omarchy/theme-backgrounds/river").read_text().splitlines() == [str(asset)]
    assert subprocess.check_output(["omarchy-theme-bg-current"], text=True, env={**os.environ,"HOME":str(HOME)}).strip() == "Blue Hour"


def test_original_assets_and_other_theme():
    for path, digest in {'.config/omarchy/backgrounds/river/02-blue-hour.png': '2f395aaa6e059412af4b5a0b8f3cf78e1e988ec8c978fe47d9eaaa3e2628a04a', '.config/omarchy/backgrounds/sand/01-dune.png': 'c9760e5a129516ff32eab347a8f31ca907f66c69667ca2ec8e96b066fa7cdac9'}.items():
        assert hashlib.sha256((HOME / path).read_bytes()).hexdigest() == digest
    assert (HOME / ".local/state/omarchy/theme-backgrounds/sand").read_text().splitlines() == [str(HOME / ".config/omarchy/backgrounds/sand/01-dune.png")]
