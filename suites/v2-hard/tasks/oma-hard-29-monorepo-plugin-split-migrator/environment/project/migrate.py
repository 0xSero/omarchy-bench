from pathlib import Path
import argparse
from publication import publish


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("prefixes", nargs=3)
    args = p.parse_args(argv)
    publish(args.source, args.output, args.prefixes)


if __name__ == "__main__":
    main()
