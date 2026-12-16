import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/gettext-bundle")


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


import gettext


def compile_catalog(folder, rows):
    source, output = folder / "src.json", folder / "out.mo"
    source.write_text(json.dumps({"language": "es", "entries": rows}))
    proc = subprocess.run(["python3", ROOT / "compile.py", source, output], timeout=5)
    return proc.returncode, output


def test_runtime(tmp_path):
    rc, output = compile_catalog(
        tmp_path,
        [
            {"id": "Open", "forms": ["Abrir"]},
            {"context": "status", "id": "Open", "forms": ["Abierto"]},
            {
                "context": "queue",
                "id": "{n} item",
                "plural": "{n} items",
                "forms": ["{n} envío", "{n} envíos"],
            },
            {"id": "día", "plural": "días", "forms": ["DÍA", "DÍAS"]},
        ],
    )
    assert rc == 0
    with output.open("rb") as stream:
        tr = gettext.GNUTranslations(stream)
    assert tr.info()["language"] == "es"
    assert tr.gettext("Open") == "Abrir" and tr.pgettext("status", "Open") == "Abierto"
    assert tr.npgettext("queue", "{n} item", "{n} items", 2) == "{n} envíos"
    assert [tr.ngettext("día", "días", n) for n in (0, 1, 2)] == ["DÍAS", "DÍA", "DÍAS"]


@pytest.mark.parametrize(
    "entries",
    [
        [{"id": "x", "forms": ["a"]}, {"id": "x", "plural": "xs", "forms": ["b", "c"]}],
        [{"id": "x", "forms": ["one", "two"]}],
        [{"id": "x", "plural": "xs", "forms": ["one"]}],
    ],
)
def test_invalid(tmp_path, entries):
    (tmp_path / "out.mo").write_bytes(b"old")
    rc, output = compile_catalog(tmp_path, entries)
    assert rc == 2 and output.read_bytes() == b"old"
