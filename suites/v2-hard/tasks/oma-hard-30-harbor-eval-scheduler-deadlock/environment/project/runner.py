import argparse, sys, json, threading, signal, fcntl
from pathlib import Path
from ledger import Ledger
from plan import read
from workers import Workers
from leases import Leases


def execute(args):
    trials = read(args.plan)
    state = args.state
    state.mkdir(parents=True, exist_ok=True)
    with (state / "owner").open("a") as owner:
        fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = Ledger(state / "results.jsonl", args.resume)
        leases = Leases(state / "leases")
        leases.recover()
        stopped = threading.Event()
        signal.signal(signal.SIGTERM, lambda *_: stopped.set())
        queue = [
            t for k, t in trials.items() if t.id not in {d[1] for d in ledger.done}
        ]
        Workers(leases, ledger, stopped).run(queue, args.workers)
        if stopped.is_set():
            return 130
        print(json.dumps(ledger.summary(trials)))
        return 0


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("plan", type=Path)
    p.add_argument("state", type=Path)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args(argv)
    if args.workers < 1:
        p.error("positive workers required")
    return execute(args)


if __name__ == "__main__":
    raise SystemExit(main())
