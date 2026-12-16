import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/.config/omarchy/plugins/workshop.launcher-search")


def test_system_tree_integrity():
    actual = subprocess.check_output(
        [
            "bash",
            "-o",
            "pipefail",
            "-c",
            "tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum",
        ],
        text=True,
    )
    assert actual == Path("/var/lib/oma-bench/share.sha256").read_text()


def invoke(payload, *args):
    return subprocess.run(
        ["python3", ROOT / "tool.py", *args],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        timeout=5,
    )


def evaluate(payload):
    proc = invoke(payload)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (
            {
                "query": " FW ",
                "apps": [
                    {"name": "Foo Writer", "id": "writer"},
                    {"name": "FW", "id": "exact"},
                    {"name": "a fw client", "id": "sub"},
                    {"name": "Fwd", "id": "prefix"},
                    {"name": "FW", "id": "gone", "hidden": True},
                ],
            },
            ["exact", "prefix", "writer", "sub"],
        ),
        (
            {
                "query": "",
                "apps": [
                    {"id": "z", "name": "a"},
                    {"id": "b", "name": " A"},
                    {"id": "c", "name": "c", "hidden": True},
                ],
            },
            ["b", "z"],
        ),
        ({"query": "SS", "apps": [{"id": "de", "name": "Straße"}]}, ["de"]),
    ],
)
def test_examples(payload, expected):
    assert evaluate(payload) == expected


def test_plugin_registration():
    subprocess.run(["omarchy-plugin-validate", ROOT], check=True, timeout=8)
    info = json.loads((ROOT / "manifest.json").read_text())
    assert info["id"] == "workshop.launcher-search"
    assert "menu" in info["kinds"]


def test_widget_refresh(tmp_path):
    import os

    manifest = json.loads((ROOT / "manifest.json").read_text())
    entry = (ROOT / manifest["entryPoints"]["menu"]).as_uri()
    data_file = tmp_path / "second input (draft);.json"
    data_file.write_text(
        json.dumps(
            {
                "query": " FW ",
                "apps": [
                    {"name": "Foo Writer", "id": "writer"},
                    {"name": "FW", "id": "exact"},
                    {"name": "a fw client", "id": "sub"},
                    {"name": "Fwd", "id": "prefix"},
                    {"name": "FW", "id": "gone", "hidden": True},
                ],
            }
        )
    )
    source = """
import QtQuick
import Quickshell

ShellRoot {
    id: harness
    property var widget
    Component.onCompleted: {
        const component = Qt.createComponent(ENTRY_URL)
        if (component.status !== Component.Ready) {
            console.error(component.errorString())
            Qt.quit()
            return
        }
        widget = component.createObject(harness, {inputFile: INPUT_PATH})
        widget.resultChanged.connect(function() {
            console.log("OMARCHY_RESULT=" + JSON.stringify(widget.result))
            Qt.quit()
        })
        widget.refresh()
    }
}
""".replace("ENTRY_URL", json.dumps(entry)).replace("INPUT_PATH", json.dumps(str(data_file)))
    shell = tmp_path / "shell.qml"
    shell.write_text(source)
    runtime = tmp_path / "runtime"
    runtime.mkdir(mode=0o700)
    env = {
        **os.environ,
        "XDG_RUNTIME_DIR": str(runtime),
        "QT_QPA_PLATFORM": "offscreen",
        "QT_QUICK_BACKEND": "software",
    }
    result = subprocess.run(
        ["qs", "--no-color", "-p", shell],
        env=env,
        stderr=subprocess.STDOUT,
        stdout=subprocess.PIPE,
        text=True,
        timeout=8,
    )
    assert result.returncode == 0, result.stdout
    rows = [
        line.partition("OMARCHY_RESULT=")[2]
        for line in result.stdout.splitlines()
        if "OMARCHY_RESULT=" in line
    ]
    assert len(rows) == 1, result.stdout
    assert json.loads(rows[0]) == ["exact", "prefix", "writer", "sub"]
