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


def test_saved_overrides():
    folder = HOME / ".local/state/omarchy/workspace-layouts"
    assert {p.name for p in folder.glob("*.lua")} == {"4.lua", "7.lua", "9.lua"}
    assert (folder / "9.lua").read_text() == '-- Leave the tablet canvas floating.\no.workspace_mode({ workspace = "9", mode = "floating" })\n'

def test_effective_lua_configuration():
    subprocess.run(["lua", "-"], cwd=HOME, text=True, check=True, input=r"""
for id, mode in pairs({ ["4"]="scrolling", ["7"]="floating", ["9"]="floating" }) do
  local called = 0
  o = { workspace_mode = function(spec)
    called = called + 1
    assert(tostring(spec.workspace) == id and spec.mode == mode)
  end }
  dofile(".local/state/omarchy/workspace-layouts/" .. id .. ".lua")
  assert(called == 1)
end
""")
