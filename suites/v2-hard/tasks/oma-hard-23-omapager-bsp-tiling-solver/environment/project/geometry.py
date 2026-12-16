from dataclasses import dataclass


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    def __post_init__(self):
        if not all(type(v) is int for v in self.as_list()) or min(self.w, self.h) < 1:
            raise ValueError("invalid rectangle")

    def as_list(self):
        return [self.x, self.y, self.w, self.h]

    def inset(self, n):
        return Rect(self.x + n, self.y + n, self.w - 2 * n, self.h - 2 * n)

    def place(self, local):
        w = min(local.w, self.w)
        h = min(local.h, self.h)
        x = max(0, min(self.w - 1, local.x))
        y = max(0, min(self.h - h, local.y))
        return Rect(self.x + x, self.y + y, w, h)

    def split(self, gap):
        if self.w >= self.h:
            left = (self.w - gap) // 2
            return Rect(self.x, self.y, left, self.h), Rect(
                self.x + left + gap, self.y, self.w - left - gap, self.h
            )
        top = (self.h - gap) // 2
        return Rect(self.x, self.y, self.w, top), Rect(
            self.x, self.y + top + gap, self.w, self.h - top - gap
        )
