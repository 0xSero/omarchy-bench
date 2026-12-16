import json
import os
from pathlib import Path
import subprocess

import pytest

PREFIX = Path(os.environ["UWSM_PREFIX"])


def launch(tmp, args):
    wrapper = tmp / "systemd-run"
    wrapper.write_text(
        "#!/usr/bin/python\nimport sys,json\nprint(json.dumps(sys.argv[1:]))\n"
    )
    wrapper.chmod(0o755)
    env = dict(
        os.environ,
        HOME=str(tmp),
        PATH=f"{tmp}:/usr/bin",
        LC_ALL="C.UTF-8",
        XDG_CURRENT_DESKTOP="Demo",
        XDG_CONFIG_HOME=str(tmp / "cfg"),
        XDG_CONFIG_DIRS=str(tmp / "syscfg"),
        XDG_DATA_HOME=str(tmp / "data"),
        XDG_DATA_DIRS=str(tmp / "shared"),
        XDG_CACHE_HOME=str(tmp / "cache"),
    )
    result = subprocess.run(
        [PREFIX / "bin/uwsm", "app", *args],
        env=env,
        capture_output=True,
        text=True,
        timeout=8,
    )
    return result


def arguments(result):
    assert result.returncode == 0, result.stderr
    argv = json.loads(result.stdout.splitlines()[-1])
    return argv[: argv.index("--")], argv[argv.index("--") + 1 :]


def desktop(tmp, cmd, action=None):
    f = tmp / "probe.desktop"
    text = (
        "[Desktop Entry]\nType=Application\nName=Paper\\sPlane\nGenericName=Art\\sTool\nExec="
        + cmd
        + "\n"
    )
    if action:
        text += (
            "Actions=Edit;\n\n[Desktop Action Edit]\nName=Quick\\sEdit\nExec="
            + action
            + "\n"
        )
    f.write_text(text)
    return str(f)


@pytest.mark.parametrize(
    ("cmd", "tail"),
    [
        (r'echo "orchid\sclub" "" end', ["orchid club", "", "end"]),
        (r'echo "col\tone" "line\ntwo"', ["col\tone", "line\ntwo"]),
        (r'echo "a\\$b" "two words" %c', ["a$b", "two words", "Paper Plane"]),
    ],
)
def test_application_launch(tmp_path, cmd, tail):
    meta, argv = arguments(launch(tmp_path, [desktop(tmp_path, cmd)]))
    assert argv == ["echo", *tail]
    assert any("Paper Plane - Art Tool" in arg for arg in meta)


def test_named_action(tmp_path):
    path = desktop(tmp_path, "echo main", r'echo "field\svalue" ""')
    _, argv = arguments(launch(tmp_path, [path + ":Edit"]))
    assert argv == ["echo", "field value", ""]


@pytest.mark.parametrize("cmd", ["echo a;b", "echo 'shell argument'", 'echo "cost$"'])
def test_invalid_spelling(tmp_path, cmd):
    result = launch(tmp_path, [desktop(tmp_path, cmd)])
    assert result.returncode != 0 and not result.stdout.lstrip().startswith("[")
