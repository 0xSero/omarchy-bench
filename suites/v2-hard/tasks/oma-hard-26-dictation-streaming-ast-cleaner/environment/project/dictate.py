import sys, json
from transcript import Transcript
from words import validate
from render import render


class Session:
    def __init__(self):
        self.words = []

    def packet(self, obj):
        if obj == {"preview": True}:
            return render(Transcript().apply(self.words))
        if obj == {"finish": True}:
            result = render(Transcript().apply(self.words))
            self.words = []
            return result
        if not isinstance(obj, dict) or set(obj) != {"words"}:
            raise ValueError("packet")
        batch = validate(obj["words"], self.words[-1].end if self.words else 0)
        self.words.extend(batch)


def main():
    s = Session()
    for line in sys.stdin:
        try:
            result = s.packet(json.loads(line))
        except (ValueError, TypeError, KeyError):
            result = {"error": "invalid input"}
        if result is not None:
            print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
