"""Terrain and resource definitions for the CivOne map."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class TerrainType(str, Enum):
    OCEAN = "ocean"
    COAST = "coast"
    PLAINS = "plains"
    GRASSLAND = "grassland"
    FOREST = "forest"
    HILLS = "hills"
    MOUNTAINS = "mountains"
    TUNDRA = "tundra"
    DESERT = "desert"
    SWAMP = "swamp"
    RIVER = "river"
    ICE = "ice"


class ResourceType(str, Enum):
    NONE = "none"
    WHEAT = "wheat"
    SILK = "silk"
    COAL = "coal"
    IRON = "iron"
    OIL = "oil"
    URANIUM = "uranium"


@dataclass(frozen=True)
class TerrainStats:
    """Metadata describing food/production/trade yields and movement cost."""

    food: int
    production: int
    trade: int
    movement_cost: float
    defense_bonus: float


TERRAIN_TABLE: dict[TerrainType, TerrainStats] = {
    TerrainType.OCEAN: TerrainStats(food=1, production=0, trade=2, movement_cost=1.0, defense_bonus=0.0),
    TerrainType.COAST: TerrainStats(food=2, production=0, trade=3, movement_cost=1.0, defense_bonus=0.0),
    TerrainType.PLAINS: TerrainStats(food=2, production=1, trade=1, movement_cost=1.0, defense_bonus=0.0),
    TerrainType.GRASSLAND: TerrainStats(food=3, production=0, trade=1, movement_cost=1.0, defense_bonus=0.0),
    TerrainType.FOREST: TerrainStats(food=1, production=2, trade=0, movement_cost=1.5, defense_bonus=0.25),
    TerrainType.HILLS: TerrainStats(food=1, production=2, trade=1, movement_cost=1.5, defense_bonus=0.5),
    TerrainType.MOUNTAINS: TerrainStats(food=0, production=1, trade=0, movement_cost=2.0, defense_bonus=0.75),
    TerrainType.TUNDRA: TerrainStats(food=1, production=1, trade=0, movement_cost=1.0, defense_bonus=0.0),
    TerrainType.DESERT: TerrainStats(food=0, production=1, trade=0, movement_cost=1.0, defense_bonus=0.0),
    TerrainType.SWAMP: TerrainStats(food=1, production=1, trade=0, movement_cost=1.5, defense_bonus=0.0),
    TerrainType.RIVER: TerrainStats(food=2, production=1, trade=2, movement_cost=1.0, defense_bonus=0.1),
    TerrainType.ICE: TerrainStats(food=0, production=0, trade=0, movement_cost=1.0, defense_bonus=0.0),
}
