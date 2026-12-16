import os
from pathlib import Path
import subprocess

import pytest

PREFIX = Path(os.environ["UWSM_PREFIX"])


def prepare(tmp, files):
    for rel, text in files:
        path = tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    args = tmp / "session"
    args.write_text(
        "__OIFS__=' \t\n'\n__WM_BIN_ID__=demo\n__SELF_NAME__=uwsm\n"
        "__LOAD_PROFILE__=false\n__RANDOM_MARK__=__dump__\n"
        "__WM_DESKTOP_NAMES__=Example\n__WM_FIRST_DESKTOP_NAME__=Example\n"
    )
    env = {
        "HOME": str(tmp),
        "PATH": "/usr/bin",
        "LC_ALL": "C",
        "XDG_CONFIG_HOME": str(tmp / "user"),
        "XDG_CONFIG_DIRS": str(tmp / "system"),
        "XDG_DATA_DIRS": str(tmp / "shared"),
    }
    run = subprocess.run(
        ["sh", next(PREFIX.rglob("prepare-env.sh")), args],
        capture_output=True,
        env=env,
        timeout=5,
    )
    assert run.returncode == 0, run.stderr
    return dict(
        v.split(b"=", 1) for v in run.stdout.split(b"__dump__", 1)[1].split(b"\0") if v
    )


@pytest.mark.parametrize(
    "path",
    ["user/uwsm/env", "system/uwsm/env.d/10-half", "user/uwsm/env-example.d/10-half"],
)
def test_invalid_fragment_is_atomic(tmp_path, path):
    env = prepare(
        tmp_path,
        [
            (path, "export TOUCHED=yes\nif ; then\n"),
            ("user/uwsm/env-example.d/90-good", "export LATER=yes\n"),
        ],
    )
    assert b"TOUCHED" not in env and env[b"LATER"] == b"yes"


@pytest.mark.parametrize(
    "suffix", [".bak", "~", ".disabled", ".example", ".sample", ".broken"]
)
def test_inactive_siblings(tmp_path, suffix):
    env = prepare(
        tmp_path,
        [
            ("user/uwsm/env.d/active", "export VALUE=live"),
            ("user/uwsm/env.d/old" + suffix, "export VALUE=stale"),
        ],
    )
    assert env[b"VALUE"] == b"live"


def test_literal_filenames_and_hierarchy(tmp_path):
    paths = [
        "shared/uwsm/env",
        "system/uwsm/env",
        "system/uwsm/env.d/50 plus",
        "user/uwsm/env",
        "user/uwsm/env.d/10\nnext",
        "user/uwsm/env.d/11*",
        "user/uwsm/env-example",
        "user/uwsm/env-example.d/last",
    ]
    files = [(s, f'export ORDER="${{ORDER:-}}{i}"') for i, s in enumerate(paths)]
    files.append(("user/uwsm/env.d/.hidden", "export ORDER=bad"))
    assert prepare(tmp_path, files)[b"ORDER"] == b"01234567"
