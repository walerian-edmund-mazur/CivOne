"""Procedural world generator with deterministic seeding."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from math import hypot
from typing import Dict, List, Tuple

from perlin_noise import PerlinNoise

from civone.core.config import GameConfig

from .geometry import Position
from .map_state import Tile, WorldMap
from .terrain import TERRAIN_TABLE, ResourceType, TerrainType


@dataclass(frozen=True)
class GeneratedWorld:
    """Bundle containing the generated world map plus start locations."""

    world_map: WorldMap
    start_positions: Tuple[Position, ...]


@dataclass
class MapGenerator:
    config: GameConfig
    num_players: int = 2
    _height_noise: PerlinNoise = field(init=False, repr=False)
    _moisture_noise: PerlinNoise = field(init=False, repr=False)
    _rng: random.Random = field(init=False, repr=False)
    _height_cache: Dict[Tuple[int, int], float] = field(init=False, repr=False, default_factory=dict)

    def __post_init__(self) -> None:
        self._rng = random.Random(self.config.seed)
        # Multi-octave Perlin noise for terrain and rainfall fields
        self._height_noise = PerlinNoise(octaves=4, seed=self.config.seed)
        self._moisture_noise = PerlinNoise(octaves=3, seed=self.config.seed + 999)

    def generate(self) -> GeneratedWorld:
        tiles: list[Tile] = []
        width, height = self.config.map_width, self.config.map_height
        self._height_cache.clear()
        for y in range(height):
            for x in range(width):
                norm_x = x / width
                norm_y = y / height
                pos = Position(x, y)
                height_value = self._height_at(norm_x, norm_y, y)
                self._height_cache[(x, y)] = height_value
                moisture = self._moisture_at(norm_x, norm_y)
                terrain = self._pick_terrain(height_value, moisture)
                tiles.append(Tile(position=pos, terrain=terrain, resource=ResourceType.NONE))

        tiles = self._add_rivers(width, height, tiles)
        tiles = self._place_specials(width, height, tiles)
        world_map = WorldMap(
            width=width,
            height=height,
            tiles=tiles,
            wrap_x=self.config.wrap_x,
            wrap_y=self.config.wrap_y,
        )
        starts = self._pick_start_positions(world_map, self.num_players)
        return GeneratedWorld(world_map=world_map, start_positions=starts)

    # region noise helpers
    def _height_at(self, norm_x: float, norm_y: float, y_row: int) -> float:
        # Blend multiple octave samples to get varied continents with subtle ridges
        sample = (
            0.55 * self._height_noise([norm_x * 1.0, norm_y * 1.0])
            + 0.3 * self._height_noise([norm_x * 2.0, norm_y * 2.0])
            + 0.15 * self._height_noise([norm_x * 4.0, norm_y * 4.0])
        )
        # Polar modifier encourages ice caps / tundra near top/bottom rows
        polar = 1 - abs((y_row / (self.config.map_height - 1)) - 0.5) * 2
        polar_bias = (0.3 - polar) * 0.4
        return sample - polar_bias

    def _moisture_at(self, norm_x: float, norm_y: float) -> float:
        sample = (
            0.6 * self._moisture_noise([norm_x, norm_y])
            + 0.4 * self._moisture_noise([norm_x * 2, norm_y * 2])
        )
        climate = self.config.climate
        return sample + climate.rainfall_bias * 0.25

    # endregion

    def _pick_terrain(self, height_value: float, moisture: float) -> TerrainType:
        if height_value < -0.35:
            return TerrainType.OCEAN
        if height_value < -0.1:
            return TerrainType.COAST
        if height_value > 0.65:
            return TerrainType.MOUNTAINS
        if height_value > 0.45:
            return TerrainType.HILLS

        if moisture > 0.45:
            return TerrainType.FOREST
        if moisture < -0.45:
            return TerrainType.DESERT
        if -0.1 <= moisture <= 0.1:
            return TerrainType.PLAINS
        if moisture > 0.1:
            return TerrainType.GRASSLAND
        return TerrainType.TUNDRA

    def _add_rivers(self, width: int, height: int, tiles: list[Tile]) -> list[Tile]:
        if not self._height_cache:
            return tiles
        river_budget = max(2, width // 20)
        candidates = sorted(
            [Position(x, y) for (x, y), value in self._height_cache.items() if value > 0.45],
            key=lambda pos: self._height_cache[(pos.x, pos.y)],
            reverse=True,
        )
        tiles_copy = list(tiles)
        for source in candidates[:river_budget]:
            path = self._trace_river(source, width, height)
            self._carve_river(path, tiles_copy, width)
        return tiles_copy

    def _trace_river(self, start: Position, width: int, height: int) -> list[Position]:
        current = start
        visited: set[Tuple[int, int]] = set()
        path: list[Position] = []
        for _ in range(width * 2):
            if (current.x, current.y) in visited:
                break
            visited.add((current.x, current.y))
            path.append(current)
            if self._is_water(current):
                break
            neighbors = current.neighbors(width, height)
            next_pos = None
            lowest_val = self._height_cache[(current.x, current.y)]
            for neighbor in neighbors:
                val = self._height_cache.get((neighbor.x, neighbor.y), lowest_val)
                if val < lowest_val:
                    lowest_val = val
                    next_pos = neighbor
            if next_pos is None:
                break
            current = next_pos
        return self._smooth_path(path)

    def _carve_river(self, path: list[Position], tiles: list[Tile], width: int) -> None:
        for pos in path:
            idx = pos.y * width + pos.x
            tile = tiles[idx]
            tiles[idx] = Tile(
                position=tile.position,
                terrain=tile.terrain,
                resource=tile.resource,
                has_river=True,
            )

    def _smooth_path(self, path: list[Position]) -> list[Position]:
        if len(path) < 4:
            return path
        control = [path[0], path[len(path) // 3], path[2 * len(path) // 3], path[-1]]
        smoothed: list[Position] = []
        steps = max(10, len(path) * 2)
        for i in range(steps):
            t = i / (steps - 1)
            x = self._cubic_bezier(control[0].x, control[1].x, control[2].x, control[3].x, t)
            y = self._cubic_bezier(control[0].y, control[1].y, control[2].y, control[3].y, t)
            pos = Position(int(round(x)), int(round(y)))
            if not smoothed or smoothed[-1] != pos:
                smoothed.append(pos)
        return smoothed

    @staticmethod
    def _cubic_bezier(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
        return (
            (1 - t) ** 3 * p0
            + 3 * (1 - t) ** 2 * t * p1
            + 3 * (1 - t) * t**2 * p2
            + t**3 * p3
        )

    def _is_water(self, pos: Position) -> bool:
        height = self._height_cache.get((pos.x, pos.y), -1.0)
        return height < -0.1

    def _place_specials(self, width: int, height: int, tiles: list[Tile]) -> list[Tile]:
        result = list(tiles)
        rules = {
            ResourceType.WHEAT: {"terrains": {TerrainType.PLAINS, TerrainType.GRASSLAND}, "density": 0.02, "radius": 4},
            ResourceType.SILK: {"terrains": {TerrainType.FOREST}, "density": 0.015, "radius": 4},
            ResourceType.IRON: {"terrains": {TerrainType.HILLS}, "density": 0.012, "radius": 5},
            ResourceType.COAL: {"terrains": {TerrainType.MOUNTAINS}, "density": 0.01, "radius": 5},
            ResourceType.OIL: {"terrains": {TerrainType.DESERT, TerrainType.SWAMP}, "density": 0.01, "radius": 6},
            ResourceType.URANIUM: {"terrains": {TerrainType.TUNDRA}, "density": 0.008, "radius": 6},
        }
        placed: Dict[ResourceType, list[Position]] = {resource: [] for resource in rules}
        for resource, rule in rules.items():
            candidates = [tile for tile in tiles if tile.terrain in rule["terrains"]]
            self._rng.shuffle(candidates)
            target_count = int(len(candidates) * rule["density"])
            for tile in candidates:
                if len(placed[resource]) >= target_count:
                    break
                if self._too_close(tile.position, placed[resource], rule["radius"]):
                    continue
                idx = tile.position.y * width + tile.position.x
                result[idx] = Tile(
                    position=tile.position,
                    terrain=tile.terrain,
                    resource=resource,
                    has_river=result[idx].has_river,
                )
                placed[resource].append(tile.position)
        return result

    def _too_close(self, pos: Position, samples: List[Position], min_dist: float) -> bool:
        for sample in samples:
            if hypot(pos.x - sample.x, pos.y - sample.y) < min_dist:
                return True
        return False

    def _pick_start_positions(self, world_map: WorldMap, count: int) -> Tuple[Position, ...]:
        candidates = [tile for tile in world_map.iter_tiles() if self._is_start_candidate(tile, world_map)]
        if not candidates:
            candidates = [
                tile
                for tile in world_map.iter_tiles()
                if tile.terrain not in (TerrainType.OCEAN, TerrainType.ICE)
            ]
        scored = sorted(candidates, key=lambda tile: self._start_score(tile, world_map), reverse=True)
        picks: list[Position] = []
        min_distance = max(6, min(world_map.width, world_map.height) // max(2, count))
        for tile in scored:
            if all(self._distance(tile.position, other) >= min_distance for other in picks):
                picks.append(tile.position)
            if len(picks) >= count:
                break
        if len(picks) < count and scored:
            for tile in scored:
                if tile.position not in picks:
                    picks.append(tile.position)
                if len(picks) >= count:
                    break
        return tuple(picks)

    def _is_start_candidate(self, tile: Tile, world_map: WorldMap) -> bool:
        if tile.terrain in (TerrainType.OCEAN, TerrainType.ICE):
            return False
        if tile.terrain in (TerrainType.MOUNTAINS,):
            return False
        neighbors = world_map.neighbors(tile.position)
        has_fresh_water = tile.has_river or any(neighbor.has_river for neighbor in neighbors)
        has_food = any(TerrainType.GRASSLAND == neighbor.terrain for neighbor in neighbors)
        return has_fresh_water and has_food

    def _start_score(self, tile: Tile, world_map: WorldMap) -> int:
        score = 0
        stats = self._stats_for(tile)
        score += stats.food * 2 + stats.production + stats.trade
        if tile.has_river:
            score += 3
        for neighbor in world_map.neighbors(tile.position):
            n_stats = self._stats_for(neighbor)
            score += n_stats.food + n_stats.production
            if neighbor.resource != ResourceType.NONE:
                score += 4
        return score

    def _stats_for(self, tile: Tile):
        return TERRAIN_TABLE[tile.terrain]

    def _distance(self, a: Position, b: Position) -> float:
        return hypot(a.x - b.x, a.y - b.y)
