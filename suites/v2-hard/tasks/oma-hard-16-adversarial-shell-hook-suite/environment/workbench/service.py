from capture import expand
import json
import subprocess
from pathlib import Path
from wire import strings


HOOKS = {"media-hook", "usb-mount-hook", "toast-markup", "clip-preview", "url-dispatch"}


def handle(request, state):
    request = expand(request, state)
    name = request["hook"]
    if name not in HOOKS:
        raise ValueError("unknown hook")
    values = request["values"]
    if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
        raise ValueError("expected argument vector")
    result = subprocess.run(
        [Path(__file__).parent / name, state, *values],
        capture_output=True,
        text=True,
        timeout=5,
    )
    if result.returncode:
        raise ValueError("hook rejected event")
    return json.loads(result.stdout)
