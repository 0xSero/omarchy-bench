import json, os, sys, subprocess
from pathlib import Path
import pytest

PROJECT = Path("/home/omarchy/i18n-icu-plural-compiler")
sys.path.insert(0, str(PROJECT))


def test_packaged_omarchy_integrity():
    import hashlib

    archive = subprocess.check_output(
        [
            "tar",
            "--sort=name",
            "--format=gnu",
            "--numeric-owner",
            "--mtime=@0",
            "-cf",
            "-",
            "-C",
            "/usr/share",
            "omarchy",
        ]
    )
    assert (
        hashlib.sha256(archive).hexdigest()
        == "03b05682b4da9e1659cebdde0a1eb73d97460a5a22bf02ee518f1ecfe03d6846"
    )
    assert (
        subprocess.check_output(["pacman", "-Q", "omarchy"], text=True).strip()
        == "omarchy 4.6.0-1"
    )


def test_existing_project_suite():
    p = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "test_project.py"],
        cwd=PROJECT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert p.returncode == 0, p.stdout + p.stderr


from translator import translate
from parser import Parser


def test_resolved_language_and_polish_residues():
    s = "{n,plural,one {one} few {few} many {many} other {other}}"
    cat = {loc: {"k": s} for loc in ("en", "fr", "pl", "ja", "es", "de")}
    for loc in cat:
        for n in list(range(202)) + [1012, 1013, 1014, 1022]:
            if loc == "ja":
                expected = "other"
            elif loc == "pl":
                expected = (
                    "one"
                    if n == 1
                    else (
                        "few"
                        if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14)
                        else "many"
                    )
                )
            else:
                expected = "one" if n == 1 or (loc == "fr" and n == 0) else "other"
            assert translate(cat, loc + "-XX", "k", {"n": n}) == expected
    cat["pl-Latn"] = {"blank": ""}
    cat["en"]["blank"] = "wrong"
    cat["en"]["missing"] = s
    assert translate(cat, "pl-Latn-PL", "blank", {}) == ""
    assert translate(cat, "pl-Latn-PL", "missing", {"n": 3}) == "other"


def test_nested_plural_stack_quotes_and_exact_precedence(tmp_path):
    s = "{n, plural, offset:1 =1 {exact #} one {one #} other {{role,select,staff {# files, {m,plural,offset:2 other {# inside}} and # left} other {#}}}} `echo {#}` '{ok}' it''s #"
    cat = {"en": {"label": s}}
    p = tmp_path / "cat"
    p.write_text(json.dumps(cat))
    for n, body in ((1, "exact 0"), (2, "one 1"), (4, "3 files, 6 inside and 3 left")):
        args = dict(n=n, m=8, role="staff")
        cmd = [sys.executable, "translator.py", p, "en-US", "label", json.dumps(args)]
        assert (
            subprocess.check_output(cmd, cwd=PROJECT, text=True).rstrip("\n")
            == body + " `echo {#}` {ok} it's #"
        )


@pytest.mark.parametrize(
    "bad",
    [
        "x}",
        "{n,plural,one {ok}}",
        "{s,select,other {yes} other {no}}",
        "{s,select,a {{bad,invalid,x {y}}} other {yes}}",
        "{s,select,other {yes}",
        "`open",
        "{n,plural,=01 {x} =1 {y} other {z}}",
    ],
)
def test_invalid_whole_catalog_entry(bad):
    with pytest.raises(ValueError):
        Parser(bad).parse()


def test_deep_select_and_lazy_arguments():
    s = "#"
    for i in range(22):
        s = "{r,select,x {" + s + "} other {{unused}}}"
    assert (
        translate(
            {"de": {"k": "{n,plural,offset:2 other {" + s + "}}"}},
            "de",
            "k",
            dict(n=14, r="x"),
        )
        == "12"
    )


def test_plural_cli_literal_pound_is_opaque():
    assert (
        translate(
            {"en": {"k": "{n,plural,other {run `echo '#'` at #; literal '#'}}"}},
            "en",
            "k",
            dict(n=4),
        )
        == "run `echo '#'` at 4; literal #"
    )
