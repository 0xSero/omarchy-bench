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
local loadfile_real = dofile
local calls = {}
dofile = function(path) table.insert(calls, path) end
require = function(name)
  table.insert(calls, name)
  if name == "default.hypr.omarchy" then assert(omarchy_default_gestures == false) end
end
loadfile_real(".config/hypr/hyprland.lua")
assert(table.concat(calls, ",") == "/usr/share/omarchy/default/hypr/bootstrap.lua,default.hypr.omarchy,hypr.monitors,hypr.input,hypr.bindings,hypr.looknfeel,hypr.autostart,default.hypr.toggles")
loadfile_real(".config/hypr/input.lua")
assert(config.input.sensitivity == 0.25 and config.input.touchpad.natural_scroll == true)
assert(config.input.touchpad.drag_3fg == 1)
""")
