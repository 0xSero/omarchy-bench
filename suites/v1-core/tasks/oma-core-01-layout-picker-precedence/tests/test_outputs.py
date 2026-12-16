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
package.path = "/usr/share/omarchy/?.lua;" .. package.path
package.loaded["default.hypr.paths"] = {config_home = "/home/omarchy/.config"}
local data = require("default.hypr.keyboard").selected()
assert(data.XKBLAYOUT == "us,de" and data.XKBVARIANT == "dvorak,")
dofile(".config/hypr/input.lua")
assert(config.input.repeat_rate == 35 and config.input.repeat_delay == 220)
assert(config.input.kb_layout == nil and config.input.kb_variant == nil)
""")
