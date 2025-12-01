"""Geometry helpers for the cylindrical CivOne map."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Position:
    x: int
    y: int

    def wrap(self, width: int, height: int, wrap_x: bool = True, wrap_y: bool = False) -> "Position":
        new_x = self.x % width if wrap_x else max(0, min(width - 1, self.x))
        new_y = self.y % height if wrap_y else max(0, min(height - 1, self.y))
        return Position(new_x, new_y)

    def neighbors(self, width: int, height: int, wrap_x: bool = True, wrap_y: bool = False) -> list["Position"]:
        deltas = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        result: list[Position] = []
        for dx, dy in deltas:
            candidate = Position(self.x + dx, self.y + dy).wrap(width, height, wrap_x, wrap_y)
            if 0 <= candidate.x < width and 0 <= candidate.y < height:
                result.append(candidate)
        return result
