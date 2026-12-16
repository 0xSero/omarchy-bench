"""Offline catalog diagnostics used by translation pack maintainers."""

import sys, json
from pathlib import Path
from parser import Parser
from syntax import Slot, Choice


def references(nodes):
    result = set()
    for node in nodes:
        if isinstance(node, (Slot, Choice)):
            result.add(node.name)
        if isinstance(node, Choice):
            for branch in node.cases.values():
                result.update(references(branch))
    return result


def inspect(catalog):
    if not isinstance(catalog, dict):
        raise ValueError("catalog must be an object")
    findings = []
    for locale, entries in sorted(catalog.items()):
        if not isinstance(entries, dict):
            findings.append(
                dict(locale=locale, key=None, error="locale table must be an object")
            )
            continue
        for key, source in sorted(entries.items()):
            if not isinstance(source, str):
                findings.append(
                    dict(locale=locale, key=key, error="message must be a string")
                )
                continue
            try:
                Parser(source).parse()
            except ValueError as err:
                findings.append(dict(locale=locale, key=key, error=str(err)))
    return findings


def argument_index(catalog):
    return {
        locale: {
            key: sorted(references(Parser(source).parse()))
            for key, source in sorted(entries.items())
        }
        for locale, entries in sorted(catalog.items())
    }


def main(argv):
    catalog = json.loads(Path(argv[0]).read_text())
    findings = inspect(catalog)
    print(
        json.dumps(
            dict(
                errors=findings, arguments=None if findings else argument_index(catalog)
            ),
            ensure_ascii=False,
        )
    )
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
