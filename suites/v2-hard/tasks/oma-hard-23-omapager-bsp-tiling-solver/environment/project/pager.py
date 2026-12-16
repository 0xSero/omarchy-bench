import sys, json
from topology import solve


def main():
    try:
        out = solve(json.load(sys.stdin))
    except (ValueError, TypeError, KeyError) as e:
        print(str(e), file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
