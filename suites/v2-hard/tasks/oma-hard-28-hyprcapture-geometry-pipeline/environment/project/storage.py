import os, fcntl, re, tempfile
from pathlib import Path


def publish(folder, fmt, data):
    folder = folder.absolute()
    folder.mkdir(parents=True, exist_ok=True)
    # Each encoder owns its publish lock.
    with (folder / (".capture." + fmt + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        numbers = []
        for p in folder.iterdir():
            match = re.fullmatch(r"capture-(\d{6,})\.(?:png|ppm)", p.name)
            if match and p.suffix == "." + fmt:
                numbers.append(int(match[1]))
        dest = folder / f"capture-{max(numbers, default=0) + 1:06}.{fmt}"
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as t:
            t.write(data)
            t.flush()
            os.fsync(t.fileno())
        os.replace(t.name, dest)
        return dest
