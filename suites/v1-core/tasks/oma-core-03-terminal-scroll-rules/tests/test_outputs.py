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


def test_class_rules():
    script = r"""local config = {}
local function merge(dst, src)
  for k, v in pairs(src) do
    if type(v) == "table" and type(dst[k]) == "table" then merge(dst[k], v)
    else dst[k] = v end
  end
end
hl = { config = function(values) merge(config, values) end }
o = {window = function(selector, effects)
  if type(selector) == "table" then selector = selector.class end
  if effects.scroll_touchpad then print(selector .. "\t" .. effects.scroll_touchpad) end
end}
dofile(".config/hypr/input.lua")
assert(config.input.sensitivity == 0.15)
"""
    rows = subprocess.check_output(["lua", "-"], input=script, cwd=HOME, text=True)
    rules = [line.split("\t") for line in rows.splitlines()]
    for name, speed in [("com.mitchellh.ghostty", 0.2), ("Alacritty", 1.5), ("kitty", 1.5),
                        ("folio", None), ("comXmitchellhXghostty", None), ("kittypad", None)]:
        matches = [float(v) for pattern, v in rules if re.fullmatch(pattern, name)]
        assert (matches[-1] if matches else None) == speed
