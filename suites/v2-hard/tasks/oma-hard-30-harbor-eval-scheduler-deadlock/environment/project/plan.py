from dataclasses import dataclass
import json


@dataclass(frozen=True)
class Trial:
    id: str
    split: str
    attempt: int
    command: tuple
    timeout: float

    @property
    def key(self):
        return self.split, self.id, self.attempt


def read(path):
    trials = {}
    for raw in json.loads(path.read_text()):
        t = Trial(
            raw["id"],
            raw["split"],
            raw["attempt"],
            tuple(raw["command"]),
            raw["timeout"],
        )
        if (
            t.split not in ("dev", "holdout")
            or not t.id
            or type(t.attempt) != int
            or t.attempt < 1
            or t.timeout <= 0
            or not t.command
        ):
            raise ValueError("invalid trial")
        trials.setdefault(t.key, t)
    return trials
