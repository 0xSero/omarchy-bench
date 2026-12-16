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


import json


def test_repaired_configuration():
    active = json.loads((HOME / '.config/omarchy/shell.json').read_text())
    # JSON object order and whitespace are immaterial.
    expected = json.loads(r"""{
  "version": 1,
  "idle": {
    "screensaver": 150,
    "lock": 300
  },
  "bar": {
    "position": "left",
    "background": "none",
    "layout": {
      "left": [
        {
          "id": "omarchy.menu"
        }
      ],
      "center": [
        {
          "id": "omarchy.clock",
          "format": "HH:mm"
        }
      ],
      "right": [
        {
          "id": "omarchy.tray"
        },
        {
          "id": "omarchy.power"
        }
      ]
    }
  },
  "plugins": [],
  "dock": {
    "position": "bottom",
    "background": "auto",
    "pinned": [
      "folio",
      "Ops Room",
      "omarchy-terminal"
    ]
  }
}""")
    assert active == expected


def test_reference_1_preserved():
    assert (HOME / '.local/share/applications/Ops Room.desktop').read_text() == '[Desktop Entry]\nType=Application\nName=Ops Room\nExec=omarchy-launch-webapp https://ops.example.test/\nTerminal=false\n'
