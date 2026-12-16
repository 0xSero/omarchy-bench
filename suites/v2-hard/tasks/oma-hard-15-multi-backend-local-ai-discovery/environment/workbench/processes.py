import re


def base(path):
    return re.split(r"[/\\\\]", path)[-1].lower()


def backend(argv):
    if not argv:
        return None
    exe = base(argv[0])
    if exe == "mise" and argv[1:2] in (["x"], ["exec"]) and "--" in argv[2:]:
        return None
    if exe == "ollama" and argv[1:2] == ["serve"]:
        return "ollama"
    if exe == "vllm" and argv[1:2] == ["serve"]:
        return "vllm"
    if exe in ("python", "python3") and argv[1:3] == [
        "-m",
        "vllm.entrypoints.openai.api_server",
    ]:
        return None
    return {
        "llama-server": "llama.cpp",
        "lemonade-server": "lemonade",
        "opencode": "opencode",
        "opencode.exe": "opencode",
    }.get(exe)


def ancestry(pid, records):
    chain = []
    visited = {pid}
    parent = records[pid]["ppid"]
    while parent in records:
        if parent in visited:
            loop = chain[chain.index(parent) :] if parent in chain else chain
            return chain, set(loop) | {parent}
        visited.add(parent)
        chain.append(parent)
        parent = records[parent]["ppid"]
    return chain, set()


def services(records):
    rows = {r["pid"]: r for r in records}
    recognized = {pid: backend(r["argv"]) for pid, r in rows.items()}
    lineage = {pid: ancestry(pid, rows) for pid in rows}
    suppress = set().union(*(loop for chain, loop in lineage.values()))
    for pid, (chain, loop) in lineage.items():
        if pid not in suppress and recognized[pid]:
            suppress.update(p for p in chain[:1] if recognized[p] == recognized[pid])
    return [
        (rows[p], recognized[p])
        for p in sorted(rows)
        if recognized[p] and p not in suppress
    ]
