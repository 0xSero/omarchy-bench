import sys, json, argparse
from pathlib import Path
from query import Parser, matches
from attachments import export
from indexer import refresh


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="operation", required=True)
    search = sub.add_parser("search")
    search.add_argument("maildir", type=Path)
    search.add_argument("cache", type=Path)
    search.add_argument("query")
    save = sub.add_parser("export")
    save.add_argument("message", type=Path)
    save.add_argument("dest", type=Path)
    args = parser.parse_args(argv)
    if args.operation == "export":
        result = export(args.message, args.dest)
    else:
        expr = Parser(args.query).parse()
        result = sorted(
            k for k, v in refresh(args.maildir, args.cache).items() if matches(expr, v)
        )
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
