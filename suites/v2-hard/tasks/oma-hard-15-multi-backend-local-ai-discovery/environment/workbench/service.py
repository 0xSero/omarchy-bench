from capture import expand
from processes import services
from endpoints import eligible
from models import normalize, vram


def handle(request, state):
    request = expand(request, state)
    output = []
    probes = []
    for row, name in services(request["processes"]):
        url = row.get("url")
        models = []
        if eligible(url):
            if url not in probes:
                probes.append(url)
            models = normalize(request["responses"].get(url))
        output.append(
            {"pid": row["pid"], "backend": name, "models": models, "vramMiB": vram(row)}
        )
    return {"services": output, "probes": probes}
