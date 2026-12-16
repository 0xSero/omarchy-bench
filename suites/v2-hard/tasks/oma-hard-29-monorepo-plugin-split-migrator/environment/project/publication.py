from pathlib import Path
import tempfile, subprocess, shutil, json
from gitio import Git
from history import split


def publish(source, output, prefixes):
    if output.exists():
        raise FileExistsError(output)
    names = [Path(p).name for p in prefixes]
    if len(set(names)) != len(names):
        raise ValueError("duplicate repository name")
    src = Git(source)
    tip = src.oid("rev-parse", "HEAD")
    snapshots = {}
    tmp = Path(tempfile.mkdtemp(dir=output.parent))
    try:
        for name, prefix in zip(names, prefixes):
            repo = tmp / name
            repo.mkdir()
            dst = Git(repo)
            dst.call("init", "-q", "-b", "main")
            snapshots[name] = split(src, dst, tip, prefix)
            subprocess.run(["omarchy-plugin-validate", str(repo)], check=True)
        (tmp / "snapshots.json").write_text(
            json.dumps(snapshots, sort_keys=True) + "\n"
        )
        tmp.rename(output)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
