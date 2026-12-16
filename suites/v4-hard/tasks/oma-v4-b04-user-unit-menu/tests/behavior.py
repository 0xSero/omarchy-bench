import os
from pathlib import Path
import subprocess

import pytest

PREFIX = Path(os.environ["UWSM_PREFIX"])


def menu(
    tmp,
    args=(),
    *,
    unit="art.target",
    state="active",
    refuse_start="no",
    refuse_stop="no",
):
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    ctl = bin_dir / "systemctl"
    ctl.write_text("""#!/usr/bin/python
import os,sys
args=sys.argv[1:]
if "show" not in args: sys.exit(99)
props=next(x for x in args if x.startswith("--property="))[11:].split(",")
def show(record):
    for k in props:
        if k in record: print(k+"="+record[k])
types=next((x for x in args if x.startswith("--type=")),"")
if types:
    units=["art.target","default.target","blockdev@dev-test.target","paint.service"]
    for idx,unit in enumerate(x for x in units if x.rsplit(".",1)[1] in types[7:].split(",")):
        if idx: print()
        show(dict(Id=unit,Names=unit,Description=unit+" demo",ActiveState=os.environ["STATE"],UnitFileState="enabled"))
else:
    show(dict(Description="Art",ActiveState=os.environ["STATE"],CanStart="yes",CanStop="yes",
              CanReload="no",CanFreeze="yes",FreezerState="running",UnitFileState="enabled",
              RefuseManualStart=os.environ["RSTART"],RefuseManualStop=os.environ["RSTOP"]))
""")
    ctl.chmod(0o755)
    chooser = bin_dir / "walker"
    chooser.write_text("""#!/usr/bin/python
from pathlib import Path
import os,sys
rows=sys.stdin.read().splitlines()
if sys.argv[-1].startswith("Select Service"):
    Path("units").write_text("\\n".join(rows))
    row=next((r for r in rows if r.endswith(" "+os.environ["UNIT"])),None)
    if row: print(row)
    else: sys.exit(1)
else:
    Path("actions").write_text("\\n".join(rows))
    sys.exit(1)
""")
    chooser.chmod(0o755)
    env = dict(
        os.environ,
        PATH=str(bin_dir) + ":/usr/bin",
        UNIT=unit,
        STATE=state,
        RSTART=refuse_start,
        RSTOP=refuse_stop,
        HOME=str(tmp),
    )
    run = subprocess.run(
        [PREFIX / "bin/uuctl", *args], cwd=tmp, env=env, capture_output=True, timeout=5
    )
    assert run.returncode == 0, run.stderr
    units = {
        r.split()[-1] for r in (tmp / "units").read_text().splitlines() if r.strip()
    }
    actions = (
        set((tmp / "actions").read_text().splitlines())
        if (tmp / "actions").exists()
        else set()
    )
    return units, actions


def test_autodetect(tmp_path):
    units, actions = menu(tmp_path, unit="paint.service")
    assert "paint.service" in units and "stop" in actions


@pytest.mark.parametrize("all_units", [False, True])
def test_target_filter(tmp_path, all_units):
    units, _ = menu(tmp_path, ("-a", "walker") if all_units else ("walker",))
    assert "art.target" in units and "paint.service" in units
    assert ("default.target" in units) == all_units
    assert "blockdev@dev-test.target" not in units


def test_target_actions(tmp_path):
    _, actions = menu(tmp_path, ("walker",))
    assert {"restart", "stop"} <= actions
    assert not actions.intersection(
        {"kill", "freeze", "thaw", "silence", "unsilence", "disable"}
    )


@pytest.mark.parametrize(
    ("state", "rs", "rt", "yes", "no"),
    [
        ("active", "yes", "no", {"stop"}, {"restart"}),
        ("active", "no", "yes", {"kill"}, {"stop", "restart"}),
        ("inactive", "yes", "no", set(), {"start", "restart"}),
        ("inactive", "no", "no", {"start"}, {"stop"}),
    ],
)
def test_manual_actions(tmp_path, state, rs, rt, yes, no):
    _, actions = menu(
        tmp_path,
        ("walker",),
        unit="paint.service",
        state=state,
        refuse_start=rs,
        refuse_stop=rt,
    )
    assert actions and yes <= actions and not actions.intersection(no)
