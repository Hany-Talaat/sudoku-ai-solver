"""Tiny rectangle type used by every UI module (Phase 7).

It is a plain tuple, so layout and hit-testing can be tested without pygame.
pygame's draw functions accept a 4-tuple wherever they expect a Rect, so a
``Box`` can be passed straight to ``pygame.draw.rect`` and friends.
"""
from __future__ import annotations

from typing import NamedTuple, Tuple


class Box(NamedTuple):
    x: int
    y: int
    w: int
    h: int

    @property
    def right(self) -> int:
        return self.x + self.w

    @property
    def bottom(self) -> int:
        return self.y + self.h

    @property
    def center(self) -> Tuple[int, int]:
        return (self.x + self.w // 2, self.y + self.h // 2)

    def contains(self, pos) -> bool:
        px, py = pos
        return self.x <= px < self.x + self.w and self.y <= py < self.y + self.h

    def inflate(self, dx: int, dy: int) -> "Box":
        return Box(self.x - dx // 2, self.y - dy // 2, self.w + dx, self.h + dy)

    def shrink(self, d: int) -> "Box":
        return Box(self.x + d, self.y + d, max(0, self.w - 2 * d), max(0, self.h - 2 * d))
