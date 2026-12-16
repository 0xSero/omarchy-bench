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


def test_effective_lua_configuration():
    subprocess.run(["lua", "-"], cwd=HOME, text=True, check=True, input=r"""
local config = {}
local function merge(dst, src)
  for k, v in pairs(src) do
    if type(v) == "table" and type(dst[k]) == "table" then merge(dst[k], v)
    else dst[k] = v end
  end
end
hl = { config = function(values) merge(config, values) end }
dofile(".config/hypr/looknfeel.lua")
assert(config.general.gaps_in == 0 and config.general.gaps_out == 0)
assert(config.general.border_size == 1 and config.general.layout == "scrolling")
assert(config.decoration.rounding == 6 and config.animations.enabled == false)
""")
