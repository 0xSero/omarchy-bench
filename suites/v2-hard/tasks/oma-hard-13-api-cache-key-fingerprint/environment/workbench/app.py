#!/usr/bin/env python3
"""Offline Omarchy plugin service. Read a request from stdin."""

import argparse
import json
import os
import sys
from pathlib import Path

from service import handle
from wire import RequestError, decode, encode


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--state", type=Path, default=Path.home() / ".local/state/marketplace"
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="read newline-delimited objects in input order",
    )
    return parser.parse_args()


def frames(stream):
    if stream:
        for line in sys.stdin.buffer:
            if line.strip():
                yield line
    else:
        yield sys.stdin.buffer.read()


def dispatch(raw, state):
    try:
        request = decode(raw)
        response = handle(request, state)
        return {"ok": True, "result": response}
    except (ValueError, KeyError, TypeError, OSError) as exc:
        # A request can contain private material. Never echo its contents.
        return {"ok": False, "error": type(exc).__name__}


def main():
    args = arguments()
    args.state.mkdir(parents=True, mode=0o700, exist_ok=True)
    status = 0
    for frame in frames(args.stream):
        reply = dispatch(frame, args.state)
        print(encode(reply), flush=True)
        if not reply["ok"]:
            status = 2
    return status


if __name__ == "__main__":
    sys.exit(main())
