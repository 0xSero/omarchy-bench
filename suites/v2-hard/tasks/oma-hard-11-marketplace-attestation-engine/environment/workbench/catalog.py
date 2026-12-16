"""Join the normalized catalog export used by the nightly marketplace build."""

from wire import strings


def index(records):
    found = {}
    for item in records:
        repo = item["repo"]
        if not isinstance(repo, str) or not repo or repo in found:
            raise ValueError("ambiguous repository")
        found[repo] = item
    return found


def observed(checks):
    latest = {}
    for check in checks:
        repo = check["repo"]
        seq = check["sequence"]
        if type(seq) is not int:
            raise ValueError("invalid catalog sequence")
        previous = latest.get(repo)
        if previous is None or seq != previous[0]:
            latest[repo] = (seq, {check["commit"]})
        elif seq == previous[0]:
            previous[1].add(check["commit"])
    for repo, (seq, commits) in latest.items():
        if len(commits) != 1:
            raise ValueError("ambiguous catalog observation")
    return {repo: next(iter(pair[1])) for repo, pair in latest.items()}


def expand(request, state):
    if "export" not in request:
        return request
    export = request["export"]
    registry = index(export["registry"])
    upstream = observed(export["checks"])
    sources = []
    for row in export["cards"]:
        repo = row["repo"]
        plugin = row["id"]
        record = registry.get(repo, {})
        source = {
            "id": plugin,
            "repo": repo,
            "upstreamObservedCommit": upstream.get(repo),
        }
        if plugin in strings(record.get("plugins", [])):
            for key in ("plugins", "listingValidatedCommit", "baseline", "review"):
                if key in record:
                    source[key] = record[key]
        sources.append(source)
    return {
        "sources": sources,
        "policy": request["policy"],
        "events": request["events"],
    }
