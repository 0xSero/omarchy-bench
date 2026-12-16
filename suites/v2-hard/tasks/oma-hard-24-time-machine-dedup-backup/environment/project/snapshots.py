import tempfile, shutil, os
from pathlib import Path
from objects import read_tree
from policy import timestamp, retention


def snapshot(cat, source, key):
    timestamp(key)
    if key in cat.rows:
        raise ValueError("duplicate id")
    cat.rows[key] = read_tree(source, cat.objects)
    cat.commit()


def prune(cat, limits):
    keep = retention(cat.rows, limits)
    cat.rows = {k: v for k, v in cat.rows.items() if k in keep}
    cat.commit()
    if os.environ.get("BACKUP_STOP") == "after-index":
        os._exit(73)
    cat.objects.collect(cat.refs())


def restore(cat, key, dest):
    files = cat.rows[key]
    if dest.exists():
        raise FileExistsError(dest)
    tmp = Path(tempfile.mkdtemp(dir=dest.parent))
    try:
        for name, blocks in files.items():
            f = tmp / name
            f.parent.mkdir(parents=True, exist_ok=True)
            with f.open("wb") as out:
                for block in blocks:
                    out.write(cat.objects.read(block))
        os.rename(tmp, dest)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
