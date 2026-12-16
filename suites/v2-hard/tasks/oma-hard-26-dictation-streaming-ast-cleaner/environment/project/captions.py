"""Render corrected word times as split WebVTT subtitle cues."""

import sys, json, argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    text: str


def clock(ms):
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"


def cues(words, max_length=64, max_duration=4000, pause=750):
    if min(max_duration, max_length, pause) < 1:
        raise ValueError("positive caption thresholds required")
    batch = []
    previous = 0

    def current():
        return Cue(
            batch[0]["start"], batch[-1]["end"], " ".join(w["text"] for w in batch)
        )

    for w in words:
        if w["start"] < previous or w["end"] < w["start"]:
            raise ValueError("non-monotonic timestamps")
        if batch and (
            w["start"] - previous >= pause
            or w["end"] - batch[0]["start"] > max_duration
            or len(current().text) + 1 + len(w["text"]) > max_length
        ):
            yield current()
            batch = []
        batch.append(w)
        previous = w["end"]
        if w["text"].endswith((".", "?", "!")):
            yield current()
            batch = []
    if batch:
        yield current()


def webvtt(segments):
    from html import escape

    out = ["WEBVTT", ""]
    for i, c in enumerate(segments, 1):
        out.extend(
            [
                str(i),
                clock(c.start) + " --> " + clock(c.end),
                escape(c.text, quote=False),
                "",
            ]
        )
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--length", type=int, default=64)
    parser.add_argument("--duration", type=int, default=4000)
    parser.add_argument("--pause", type=int, default=750)
    args = parser.parse_args()
    result = json.load(sys.stdin)
    sys.stdout.write(
        webvtt(cues(result["words"], args.length, args.duration, args.pause))
    )


if __name__ == "__main__":
    main()
