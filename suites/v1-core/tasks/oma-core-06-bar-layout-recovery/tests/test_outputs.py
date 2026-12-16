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
    "background": "opaque",
    "layout": {
      "left": [
        {
          "id": "omarchy.menu"
        },
        {
          "id": "omarchy.workspaces"
        }
      ],
      "center": [
        {
          "id": "omarchy.clock",
          "format": "ddd HH:mm"
        }
      ],
      "right": [
        {
          "id": "omarchy.tray"
        },
        {
          "id": "omarchy.audio"
        },
        {
          "id": "omarchy.power"
        }
      ]
    }
  },
  "plugins": [],
  "dock": {
    "pinned": [
      "folio",
      "omacalc"
    ]
  }
}""")
    assert active == expected


def test_reference_1_preserved():
    assert (HOME / 'Recovery/before-refresh.json').read_text() == '{\n  "version": 1,\n  "idle": {\n    "screensaver": 150,\n    "lock": 300\n  },\n  "bar": {\n    "position": "left",\n    "background": "none",\n    "layout": {\n      "left": [\n        {\n          "id": "omarchy.menu"\n        },\n        {\n          "id": "omarchy.workspaces"\n        }\n      ],\n      "center": [\n        {\n          "id": "omarchy.clock",\n          "format": "ddd HH:mm"\n        }\n      ],\n      "right": [\n        {\n          "id": "omarchy.tray"\n        },\n        {\n          "id": "omarchy.audio"\n        }\n      ]\n    }\n  },\n  "plugins": []\n}\n'
