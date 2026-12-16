from urllib.parse import quote


def report(rows):
    results = []
    escaped = {(quote(uri, safe="/"), line, rule) for uri, line, rule in rows}
    for uri, line, rule in sorted(escaped):
        location = {"artifactLocation": {"uri": uri}, "region": {"startLine": line}}
        results.append(
            {
                "ruleId": rule,
                "message": {"text": rule},
                "locations": [{"physicalLocation": location}],
            }
        )
    return {
        "version": "2.1.0",
        "runs": [
            {"tool": {"driver": {"name": "Omarchy baseline"}}, "results": results}
        ],
    }
