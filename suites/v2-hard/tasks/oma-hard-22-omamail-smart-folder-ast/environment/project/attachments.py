from pathlib import Path
from mimeio import load


def export(path, dest):
    dest.mkdir(parents=True, exist_ok=True)
    names = []
    for part in load(path).walk():
        name = part.get_filename()
        if name is None:
            continue
        name = name.replace("\\", "/").split("/")[-1]
        if name in ("", ".", ".."):
            name = "attachment"
        basename = Path(name)
        n = 1
        while True:
            candidate = dest / (
                name if n == 1 else f"{basename.stem}-{n}{basename.suffix}"
            )
            try:
                with candidate.open("xb") as f:
                    f.write(part.get_payload(decode=True) or b"")
                names.append(candidate.name)
                break
            except FileExistsError:
                if candidate.is_file():
                    names.append(candidate.name)
                break
    return names
