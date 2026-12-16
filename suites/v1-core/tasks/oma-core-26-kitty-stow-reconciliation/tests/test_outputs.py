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


def test_kitty_source_of_truth():
    config = HOME / ".config/kitty/kitty.conf"
    source = HOME / "dotfiles/kitty/.config/kitty/kitty.conf"
    assert config.is_symlink() and not os.path.isabs(os.readlink(config))
    assert config.resolve(strict=True) == source.resolve(strict=True)
    lines = config.read_text().splitlines()
    assert "# Workstation terminal" in lines
    tokens = [line.split() for line in lines if line.strip() and not line.lstrip().startswith("#")]
    assert [row[1:] for row in tokens if row[0] == "include"] in [
        [["~/.local/state/omarchy/current/theme/kitty.conf"]],
        [["/home/omarchy/.local/state/omarchy/current/theme/kitty.conf"]]]
    for key, value in [("font_size","14"), ("window_padding_width","18"), ("font_family","Iosevka")]:
        assert [row[1:] for row in tokens if row[0] == key][-1] == [value]
    assert ["map", "ctrl+shift+y", "paste_from_clipboard"] in tokens


def test_dotfiles_history_and_scope():
    root = HOME / "dotfiles"
    def git(*args):
        return subprocess.check_output(["git", "-c", f"safe.directory={root}", "-C", root, *args], text=True)
    assert git("rev-list","--count","HEAD").strip() == "1"
    assert git("show","HEAD:kitty/.config/kitty/kitty.conf") == '# Workstation terminal\ninclude ~/.config/omarchy/current/theme/kitty.conf\nfont_family Iosevka\nfont_size 11\nmap ctrl+shift+y paste_from_clipboard\n'
    assert (root / "notes.txt").read_text() == "Keep the tablet shortcut.\n"
    assert git("status","--porcelain").splitlines() == [" M kitty/.config/kitty/kitty.conf"]
