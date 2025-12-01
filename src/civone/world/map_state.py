"""Immutable world map state and helper accessors."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from .geometry import Position
from .terrain import ResourceType, TerrainType


@dataclass(frozen=True)
class Tile:
    position: Position
    terrain: TerrainType
    resource: ResourceType = ResourceType.NONE
    has_river: bool = False


class WorldMap:
    """Collection of tiles and helpers for lookup/iteration."""

    def __init__(
        self,
        width: int,
        height: int,
        tiles: Sequence[Tile],
        wrap_x: bool = True,
        wrap_y: bool = False,
    ) -> None:
        if len(tiles) != width * height:
            raise ValueError("Tile count must equal width * height")
        self.width = width
        self.height = height
        self._tiles = list(tiles)
        self.wrap_x = wrap_x
        self.wrap_y = wrap_y

    def index(self, position: Position) -> int:
        pos = position.wrap(self.width, self.height, self.wrap_x, self.wrap_y)
        return pos.y * self.width + pos.x

    def tile_at(self, position: Position) -> Tile:
        return self._tiles[self.index(position)]

    def iter_tiles(self) -> Iterable[Tile]:
        yield from self._tiles

    def neighbors(self, position: Position) -> list[Tile]:
        return [self.tile_at(pos) for pos in position.neighbors(self.width, self.height, self.wrap_x, self.wrap_y)]

    def replace_tile(self, tile: Tile) -> "WorldMap":
        tiles = list(self._tiles)
        tiles[self.index(tile.position)] = tile
        return WorldMap(
            width=self.width,
            height=self.height,
            tiles=tiles,
            wrap_x=self.wrap_x,
            wrap_y=self.wrap_y,
        )
