from catalog import expand, manifest_entries
import json
from pathlib import Path
from locate import entry
from policy import inspect
from sarif import report


def handle(request, state):
    request = expand(request, state)
    root = Path(request.get("root", Path(__file__).parent / "corpus"))
    rows = []
    for manifest in sorted(root.glob("*/manifest.json")):
        data = json.loads(manifest.read_text())
        entries, invalid = manifest_entries(data)
        if invalid:
            rows.append((manifest.relative_to(root).as_posix(), 1, "entry-boundary"))
        for declared in entries:
            path = entry(manifest.parent, declared)
            if path is None:
                rows.append(
                    (manifest.relative_to(root).as_posix(), 1, "entry-boundary")
                )
                continue
            for line, rule in inspect(path.read_text()):
                rows.append((path.relative_to(root).as_posix(), line, rule))
    return report(rows)
