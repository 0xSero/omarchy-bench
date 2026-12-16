import gzip
import os
from pathlib import Path
import shutil
import subprocess
import pytest

TESTS = Path("/tests")
CHECKOUT = Path("/home/omarchy/shibumi-shell")
SCRIPT = TESTS / "upstream/tests/contract-regression.sh"

def run(args, cwd, env=None):
    return subprocess.run(args, cwd=cwd, env={**os.environ, "QT_QPA_PLATFORM": "offscreen",
                          "QT_FORCE_STDERR_LOGGING": "1", "QT_QUICK_BACKEND": "software", **(env or {})}, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, timeout=15)

@pytest.fixture
def tree(tmp_path):
    (tmp_path / "hancore.shibumi.bar").symlink_to(CHECKOUT / "hancore.shibumi.bar")
    (tmp_path / "tests").mkdir()
    return tmp_path

@pytest.mark.parametrize("case", ["upstream", "monitors", "rounding", "workspace", "special"])
def test_qml_coverage(tree, case):
    source = TESTS / ("upstream/tests/fullscreen-input-regression.qml" if case == "upstream" else "cover.qml")
    fixture = tree / "tests" / source.name
    shutil.copyfile(source, fixture)
    args = ["qml6", str(fixture)]
    if case != "upstream":
        args += ["--", case]
    proc = run(args, tree)
    marker = "fullscreen input regression passed" if case == "upstream" else "coverage passed " + case
    assert proc.returncode == 0 and marker in proc.stdout, proc.stdout
    print("qml6:", marker)

def test_upstream_fullscreen_contract(tree):
    # The complete release gate pins another Quickshell package. Execute its exact
    # fullscreen mask and refresh assertions against the candidate installation.
    script = SCRIPT.read_text()
    start = script.index("if [[ $(rg '^[[:space:]]*mask:")
    end = script.index("for backdrop_contract in", start)
    binary = tree / "rg"
    binary.write_bytes(gzip.decompress((TESTS / "tools/rg.gz").read_bytes()))
    binary.chmod(0o755)
    proc = run(["bash", "-eu", "-o", "pipefail", "-c",
                'fail() { echo "$*" >&2; exit 1; }\n' + script[start:end]], CHECKOUT,
               {"PATH": str(tree) + ":" + os.environ["PATH"]})
    assert proc.returncode == 0, proc.stdout

def test_per_output_bindings_and_events(tmp_path):
    import re
    plugin = CHECKOUT / "hancore.shibumi.bar"
    panel = (plugin / "core/BarPanel.qml").read_text()
    bar = (plugin / "Bar.qml").read_text()
    def block(pattern, text):
        match = re.search(pattern, text, re.MULTILINE | re.DOTALL)
        assert match, pattern
        return match[0]
    host = block(r"^[ \t]*Connections\s*\{\s*target:\s*Hyprland\s+function onRawEvent\(.*?^[ \t]*\}", bar)
    binding = block(r"^[ \t]*readonly property bool underFullscreen:.*?^[ \t]*\}", panel)
    geometry = block(r"^[ \t]*Connections\s*\{\s*target:\s*barWindow\.screen\s+.*?^[ \t]*\}", panel)
    mask = block(r"^[ \t]*mask:[^\n]+", panel)
    regions = re.findall(r"^[ \t]*Region\s*\{.*?^[ \t]*\}", panel, re.MULTILINE | re.DOTALL)
    # Offscreen has no layer-shell backend. Project the live bindings and real
    # Region objects, substituting only the hardware event/model source.
    body = "\n".join([binding, geometry, re.sub(r"^([ \t]*)mask:", r"\1property var mask:", mask), *regions])
    qml = (TESTS / "panel.qml.in").read_text().replace("// HOST_EVENTS", host.replace("Hyprland","compositor"))
    qml = qml.replace("// PANEL_BINDINGS", body.replace("Hyprland","compositor"))
    (tmp_path / "FullscreenInput.js").symlink_to(plugin / "core/FullscreenInput.js")
    script = tmp_path / "shell.qml"
    script.write_text(qml)
    runtime = tmp_path / "runtime"
    runtime.mkdir(mode=0o700)
    proc = run(["quickshell", "-p", str(tmp_path)], tmp_path, {"XDG_RUNTIME_DIR": str(runtime)})
    assert proc.returncode == 0 and "bound mask and events passed" in proc.stdout, proc.stdout
    print("quickshell: bound mask and events passed")
