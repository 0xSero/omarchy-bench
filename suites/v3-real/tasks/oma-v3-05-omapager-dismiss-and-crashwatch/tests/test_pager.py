import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import pytest

TESTS = Path("/tests")
PLUGIN = Path("/home/omarchy/omapager")
ACTION = PLUGIN / "bin/omapager-action"

@pytest.fixture
def desktop(tmp_path):
    apps = tmp_path / "data/applications"
    apps.mkdir(parents=True)
    (apps / "observer.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=Receiver\n"
        "Exec=/tests/recorder open %f\nMimeType=text/plain;\n")
    config = tmp_path / "config"
    config.mkdir()
    (config / "mimeapps.list").write_text("[Default Applications]\ntext/plain=observer.desktop\n")
    subprocess.run(["update-desktop-database", str(apps)], check=True)
    install = tmp_path / "distribution/bin"
    install.mkdir(parents=True)
    (install / "omarchy-agent-crash").symlink_to(TESTS / "recorder")
    doc = tmp_path / "received #1 (final).txt"
    doc.write_text("ordinary text document\n")
    runtime = tmp_path / "runtime"
    runtime.mkdir(mode=0o700)
    return {**os.environ, "HOME": str(tmp_path), "XDG_DATA_HOME": str(apps.parent),
            "XDG_CONFIG_HOME": str(config), "XDG_RUNTIME_DIR": str(runtime),
            "OMARCHY_PATH": str(install.parent), "QT_QPA_PLATFORM": "offscreen",
            "QT_QUICK_BACKEND": "software", "QT_FORCE_STDERR_LOGGING": "1",
            "DISPLAY": ":76", "XDG_CURRENT_DESKTOP": "generic",
            "DROP_FILE": str(doc), "ACTION_LOG": str(tmp_path / "calls.jsonl")}

def calls(env):
    log = Path(env["ACTION_LOG"])
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

@pytest.mark.parametrize("case", ["crash", "taildrop"])
def test_direct_activation(desktop, case):
    doc = desktop["DROP_FILE"]
    args = ["xdg-open", doc] if case == "taildrop" else ["omarchy-agent-crash", "315"]
    result = subprocess.run([ACTION, *args], env=desktop, capture_output=True, timeout=8)
    assert result.returncode == 0, result.stderr
    assert calls(desktop) == ([["open", doc]] if case == "taildrop" else [["315"]])
    print("observed helper dispatch", case, calls(desktop))

@pytest.mark.parametrize("case", ["directory", "executable", "symlink", "launcher", "foreign", "extra", "pid"])
def test_direct_refusal(desktop, tmp_path, case):
    doc = Path(desktop["DROP_FILE"])
    link = tmp_path / "alias.txt"
    link.symlink_to(doc)
    launcher = tmp_path / "sample.desktop"
    launcher.write_text("ordinary test data")
    if case == "executable":
        doc.chmod(0o755)
    args = {"directory": ["xdg-open", str(tmp_path)], "executable": ["xdg-open", str(doc)],
            "symlink": ["xdg-open", str(link)], "launcher": ["xdg-open", str(launcher)],
            "foreign": ["unsupported-viewer", str(doc)], "extra": ["xdg-open", str(doc), "unused"],
            "pid": ["omarchy-agent-crash", "2147483648"]}[case]
    assert ACTION.is_file()
    result = subprocess.run([ACTION, *args], env=desktop, capture_output=True, timeout=8)
    assert result.returncode != 0 and not calls(desktop)

@pytest.mark.parametrize("case", ["rapid", "stack", "selected", "security", "taildrop", "taildrop-refused", "crash"])
def test_service(desktop, tmp_path, case):
    config = tmp_path / "shell"
    plugin = config / "Plugin"
    plugin.mkdir(parents=True)
    for name in ("Commons", "Ui"):
        (config / name).symlink_to(Path("/usr/share/omarchy/shell") / name)
    for path in [*PLUGIN.glob("*.js"), PLUGIN / "bin"]:
        (plugin / path.name).symlink_to(path)
    # Offscreen has no PanelWindow backend. Exclude only the final visual Variants,
    # leaving the real service, layout, exit state, IPC and activation code intact.
    service = (PLUGIN / "Service.qml").read_text()
    service, marker, visual = service.rpartition("\n  Variants {")
    assert marker and "PanelWindow {" in visual
    service = service.replace('    target: "notifications"', '    id: notificationIpc\n    target: "notifications"')
    (plugin / "Service.qml").write_text(service + "\n  property alias fixtureToasts: toasts\n"
                                         "  property alias fixtureNotifications: notificationIpc\n}\n")
    shutil.copyfile(TESTS / "pager-probe.qml", config / "shell.qml")
    if case == "taildrop-refused":
        Path(desktop["DROP_FILE"]).chmod(0o755)
    proc = subprocess.run(["dbus-run-session", "--", "quickshell", "-p", str(config)],
                          env={**desktop, "CASE": case}, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, timeout=10)
    assert proc.returncode == 0 and "pager passed " + case in proc.stdout, proc.stdout
    print("quickshell: pager passed", case)
    if case == "taildrop-refused":
        time.sleep(.25)
        assert not calls(desktop)
    if case in {"crash", "taildrop"}:
        for _ in range(60):
            if calls(desktop):
                break
            time.sleep(.05)
        assert calls(desktop) == ([["741"]] if case == "crash" else [["open", desktop["DROP_FILE"]]])
