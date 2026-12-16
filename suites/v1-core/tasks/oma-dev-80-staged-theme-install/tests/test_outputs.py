from pathlib import Path
import subprocess


ROOT = Path("/home/omarchy/src/staged-theme-install")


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


import os
import shutil
import stat


def test_package_roundtrip(tmp_path):
    project = tmp_path / "source copy"
    shutil.copytree(ROOT, project)
    source = project / "theme"
    (source / "backgrounds/late night.png").write_bytes(b"additional asset")
    (source / "backgrounds/alias.png").symlink_to(source / "backgrounds/evening.png")
    staged = tmp_path / "package root"
    staged.mkdir()
    target = staged / "opt/Omarchy Tools/share/omarchy-themes/ink"
    env = {**os.environ, "DESTDIR": str(staged), "PREFIX": "/opt/Omarchy Tools"}
    names = {
        "colors.toml",
        "backgrounds/late night.png",
        "backgrounds/evening.png",
        "backgrounds/first light.png",
    }
    before = {p.relative_to(source): p.read_bytes() for p in source.rglob("*") if p.is_file()}

    def stage(action):
        subprocess.run(
            ["bash", project / "stage.sh", action], env=env, cwd=tmp_path, check=True, timeout=5
        )

    for _ in range(2):
        stage("install")
        assert {str(p.relative_to(target)) for p in staged.rglob("*") if p.is_file()} == names
        for name in names:
            assert (target / name).read_bytes() == before[Path(name)]
            assert stat.S_IMODE((target / name).stat().st_mode) == 0o644
    user = target / "backgrounds/private.jpg"
    user.touch()
    stage("uninstall")
    assert {p for p in staged.rglob("*") if p.is_file()} == {user}
    user.unlink()
    stage("uninstall")
    stage("uninstall")
    assert not target.exists()
    assert before == {
        p.relative_to(source): p.read_bytes() for p in source.rglob("*") if p.is_file()
    }
