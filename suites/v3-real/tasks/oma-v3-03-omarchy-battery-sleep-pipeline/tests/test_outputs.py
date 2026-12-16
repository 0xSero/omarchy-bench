import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import pytest


ROOT = Path("/home/omarchy/omarchy-power")
TESTS = Path("/tests")
FIX = TESTS / "fixtures"


@pytest.fixture
def laptop(tmp_path):
    shutil.copytree(FIX / "sys", tmp_path / "sys")
    for folder in ("run", "state/omarchy/battery", "runtime", "logs", "config", "cache", "home"):
        (tmp_path / folder).mkdir(parents=True, mode=0o700)
    env = dict(os.environ, HOME=str(tmp_path / "home"), XDG_STATE_HOME=str(tmp_path / "state"),
               XDG_CACHE_HOME=str(tmp_path / "cache"), XDG_CONFIG_HOME=str(tmp_path / "config"),
               XDG_RUNTIME_DIR=str(tmp_path / "runtime"), QT_QPA_PLATFORM="offscreen", QT_FORCE_STDERR_LOGGING="1",
               QT_LOGGING_TO_CONSOLE="1",
               QSG_RHI_BACKEND="software", QT_QUICK_BACKEND="software", QML_DISABLE_DISK_CACHE="1",
               OMARCHY_PATH=str(ROOT), PATH=f"/tests/bin:{ROOT}/bin:/usr/bin",
               OMARCHY_POWER_SUPPLY_PATH=str(tmp_path / "sys/class/power_supply"),
               OMARCHY_SLEEP_RUN_DIR=str(tmp_path / "run"), OMARCHY_SLEEP_STATE_DIR=str(tmp_path / "logs"),
               OMARCHY_MEM_SLEEP_PATH=str(tmp_path / "sys/power/mem_sleep"),
               OMARCHY_SUSPEND_STATS_PATH=str(tmp_path / "sys/power/suspend_stats"),
               OMARCHY_CPUIDLE_PATH=str(tmp_path / "sys/cpuidle"), OMARCHY_PMC_DEBUG_PATH=str(tmp_path / "no-pmc"),
               OMARCHY_AMD_PMC_DEBUG_PATH=str(tmp_path / "no-amd"), OMARCHY_UPTIME_PATH=str(tmp_path / "uptime"))
    return tmp_path, env


def replay(laptop, ac=False):
    base, env = laptop
    supply = Path(env["OMARCHY_POWER_SUPPLY_PATH"])
    (supply / "AC/online").write_text(f"{int(ac)}\n")
    for line in (FIX / "sleep-journal.jsonl").read_text().splitlines():
        event = json.loads(line)
        (base / "uptime").write_text(f"{event['uptime_s']}.00 0.00\n")
        (supply / "BAT0/energy_now").write_text(f"{event['energy_uwh']}\n")
        subprocess.run([ROOT / "default/systemd/system-sleep/omarchy-sleep-stats",
                        event["action"], "suspend"], env=env, check=True, timeout=5)
    assert (base / "logs/sleep-history.tsv").stat().st_size


def battery(laptop):
    result = subprocess.run([ROOT / "bin/omarchy-battery-status", "--shell"], env=laptop[1],
                            capture_output=True, text=True, timeout=8, check=True)
    return dict(line.split("\t", 1) for line in result.stdout.splitlines())


@pytest.mark.parametrize("after_reboot", [False, True])
def test_deep_sleep_and_dual_battery_estimate(laptop, after_reboot):
    replay(laptop)
    if after_reboot:
        (laptop[0] / "run/last-sleep").unlink()
    result = battery(laptop)
    assert result["sleep_mode"] == "deep" and result["sleep_duration"] == "2h"
    assert result["sleep_drain_w"] == "0.5W"
    assert float(result["sleep_standby_hours"]) == pytest.approx(80.0)


def test_partial_pack_telemetry_uses_display_battery(laptop):
    replay(laptop)
    (Path(laptop[1]["OMARCHY_POWER_SUPPLY_PATH"]) / "BAT1/charge_now").unlink()
    assert float(battery(laptop)["sleep_standby_hours"]) == pytest.approx(40.0)


@pytest.mark.parametrize("age_days", [1, 8])
def test_sleep_history_recency(laptop, age_days):
    now = int(time.time())
    raw = (FIX / "history.tsv").read_text().replace("@old@", str(now-12*86400))
    (laptop[0] / "logs/sleep-history.tsv").write_text(raw.replace("@recent@", str(now-age_days*86400)))
    result = battery(laptop)
    if age_days == 1:
        assert result["sleep_duration"] == "2h" and result["sleep_mode"] == "deep"
    else:
        assert not any(key.startswith("sleep_") for key in result)


def test_ac_measurement_is_suppressed(laptop):
    replay(laptop, ac=True)
    assert not any(key.startswith("sleep_") for key in battery(laptop))


def measured(args, env):
    out = subprocess.run(args, env=env, text=True, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, timeout=12)
    values = [line.split("MEASURED ", 1)[1] for line in out.stdout.splitlines() if "MEASURED " in line]
    assert out.returncode == 0 and len(values) == 1, out.stdout[-8000:]
    return json.loads(values[0])


def test_offscreen_model_timeline(laptop):
    assert measured(["qml6", "/tests/model.qml"], laptop[1]) == [120, 4, 60, 24]


@pytest.mark.parametrize("scenario", ["panel", "usage", "timeline"])
def test_quickshell_with_real_file_io(laptop, scenario):
    base, env = laptop
    replay(laptop)
    config = base / "session"
    config.mkdir()
    shutil.copyfile(TESTS / f"{scenario}.qml", config / "shell.qml")
    for name, path in [("Commons","Commons"),("Ui","Ui"),("battery","plugins/services/battery"),
                       ("power","plugins/panels/power")]:
        source = ROOT / "shell" / path
        if name == "battery" and scenario == "timeline":
            # Substitute only the clock input. Keep the candidate's actual service,
            # FileView persistence, timers and UPower signal handlers in this run.
            (config / name).mkdir()
            (config / "clock").symlink_to(TESTS / "clock")
            body = (source / "Service.qml").read_text().replace("Date.now()", "(Trace.WallTime.seconds * 1000)")
            (config / name / "Service.qml").write_text('import "../clock" as Trace\n' + body)
            for sibling in source.iterdir():
                if sibling.name != "Service.qml":
                    (config / name / sibling.name).symlink_to(sibling)
        else:
            (config / name).symlink_to(source)
    result = measured(["dbus-run-session", "--", "bash", "/tests/run-shell.sh", str(config)],
                      dict(env, SCENARIO=scenario))
    if scenario == "panel":
        assert result.get("Deep sleep") == "0.5W" and result.get("Stand-by") == "3d 8h", result
    elif scenario == "timeline":
        assert result == [67, 67, 65.8, 65.8, 65.6]
    else:
        # Sampled from FileView before session teardown can force a final save.
        assert result == [65, 2]
