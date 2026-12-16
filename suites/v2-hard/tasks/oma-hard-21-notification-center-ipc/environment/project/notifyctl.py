"""Small tray-side client for the notification service."""

import argparse
import json
import sys
from client import Client


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--socket", required=True)
    ops = p.add_subparsers(dest="operation", required=True)
    send = ops.add_parser("send", help="Submit a notification")
    send.add_argument("app")
    send.add_argument("body")
    send.add_argument(
        "--urgency", choices=["critical", "normal", "low"], default="normal"
    )
    list_command = ops.add_parser("history", help="List retained notifications")
    list_command.add_argument("--app")
    list_command.add_argument("--after", type=int, default=0)
    list_command.add_argument("--limit", type=int)
    mode = ops.add_parser("dnd")
    mode.add_argument("state", choices=["on", "off"])
    watch = ops.add_parser("watch", help="Print an event per line")
    watch.add_argument("--app")
    return p


def select(groups, app=None, after=0, limit=None):
    if limit is not None and limit < 0:
        raise ValueError("negative history limit")
    selected = []
    for group, records in groups.items():
        if app is None or group == app:
            selected.extend(r for r in records if r["id"] > after)
    selected.sort(key=lambda r: r["id"])
    if limit == 0:
        return []
    return selected[-limit:] if limit is not None else selected


def main(argv=None):
    args = parser().parse_args(argv)
    with Client(args.socket) as client:
        if args.operation == "send":
            out = client.call(
                "notify", app=args.app, body=args.body, urgency=args.urgency
            )
        elif args.operation == "history":
            out = select(client.call("groups"), args.app, args.after, args.limit)
        elif args.operation == "dnd":
            out = client.call("dnd", enabled=args.state == "on")
        else:
            client.call("subscribe")
            client.conn.settimeout(None)
            while True:
                try:
                    event = client.receive()
                except EOFError:
                    return
                if event.get("method") != "event":
                    continue
                if args.app is None or event["params"]["app"] == args.app:
                    print(json.dumps(event["params"], ensure_ascii=False), flush=True)
        print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
