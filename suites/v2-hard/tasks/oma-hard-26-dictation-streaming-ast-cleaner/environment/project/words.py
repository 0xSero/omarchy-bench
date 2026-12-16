from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Word:
    text: str
    start: int
    end: int
    literal: bool = False

    def display(self, text):
        return dict(text=text, start=self.start, end=self.end)


def validate(batch, previous):
    if not isinstance(batch, list):
        raise ValueError("word list")
    words = []
    for raw in batch:
        s = raw["start"]
        e = raw["end"]
        t = raw["text"]
        if (
            type(s) is not int
            or type(e) is not int
            or s < previous
            or e < s
            or not isinstance(t, str)
            or not t
            or any(x.isspace() for x in t)
        ):
            raise ValueError("invalid word")
        words.append(Word(t, s, e))
        previous = e
    return words


def align(old, new):
    a = new[0].start
    b = new[-1].end
    m = len(new)
    return [
        Word(w.text, a + (b - a) * i // m, a + (b - a) * (i + 1) // m, w.literal)
        for i, w in enumerate(new)
    ]
