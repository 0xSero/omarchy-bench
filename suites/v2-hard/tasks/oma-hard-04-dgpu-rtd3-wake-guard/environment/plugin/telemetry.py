import math
import subprocess
from pathlib import Path

def query(root, address):
    driver = Path(__file__).with_name("nvidia-smi")
    p = subprocess.run([driver, root, address], capture_output=True, text=True)
    try:
        value = float(p.stdout.strip())
    except ValueError:
        return None
    if p.returncode or not math.isfinite(value) or value < 0:
        return None
    return value

def observe(root, node, runtime, now, row):
    watts = query(root, node.name)
    row["watts"] = watts
    return {"state":"active" if runtime == "active" else "idle", "watts":watts}
