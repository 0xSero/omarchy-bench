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


def run(tmp, user="", system="", key=None, identifier="work", args=None, generic=""):
    appdir = tmp / "data/applications"
    appdir.mkdir(parents=True)
    (appdir / (identifier + ".desktop")).write_text(
        "[Desktop Entry]\nType=Application\nName=Terminal\n"
        "Categories=TerminalEmulator;\nExec=echo term\n" + ((key + "\n") if key else "")
    )
    for name, text in [
        ("cfg/Demo-xdg-terminals.list", user),
        ("cfg/xdg-terminals.list", generic),
        ("syscfg/xdg-terminals.list", system),
    ]:
        path = tmp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n" + identifier + ".desktop\n")
    _, argv = arguments(
        launch(
            tmp, ["-T", "--", *(args if args is not None else ["true", "has space"])]
        )
    )
    return argv


def test_priority_and_other_terminal(tmp_path):
    result = run(
        tmp_path,
        "/unknown:other.desktop:--bogus\n/execarg_default:other.desktop:-x\n"
        "/execarg_default:work.desktop:--go:command",
        "/execarg_default:work.desktop:-z",
        generic="/execarg_default:work.desktop:-g",
    )
    assert result == ["echo", "term", "--go:command", "true", "has space"]


def test_empty_default(tmp_path):
    assert run(
        tmp_path, "/execarg_default:work.desktop:", "/execarg_default:work.desktop:-z"
    ) == ["echo", "term", "true", "has space"]


@pytest.mark.parametrize("key", ["X-TerminalArgExec", "ExecArg", "X-ExecArg"])
def test_explicit_metadata_wins(tmp_path, key):
    assert (
        run(tmp_path, "/execarg_default:work.desktop:--other", key=key + "=--entry")[2]
        == "--entry"
    )


def test_absent_setting(tmp_path):
    assert run(tmp_path, "/execarg_default:other.desktop:--wrong")[2] == "-e"


def test_default_from_lower_list(tmp_path):
    assert run(tmp_path, system="/execarg_default:work.desktop:--lower")[2] == "--lower"


def test_no_extra_separator_for_empty_launch(tmp_path):
    assert run(tmp_path, "/execarg_default:work.desktop:--run", args=[]) == [
        "echo",
        "term",
    ]
