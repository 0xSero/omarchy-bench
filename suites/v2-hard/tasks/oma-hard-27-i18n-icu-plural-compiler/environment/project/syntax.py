from dataclasses import dataclass


@dataclass(frozen=True)
class Text:
    value: str


@dataclass(frozen=True)
class Slot:
    name: str


@dataclass(frozen=True)
class Pound:
    pass


@dataclass(frozen=True)
class Choice:
    name: str
    kind: str
    offset: int
    cases: dict
