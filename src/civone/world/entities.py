"""City, unit, and player models."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Tuple

from .geometry import Position


class GovernmentType(str, Enum):
    DESPOTISM = "despotism"
    MONARCHY = "monarchy"
    REPUBLIC = "republic"
    DEMOCRACY = "democracy"
    COMMUNISM = "communism"


@dataclass(frozen=True)
class City:
    id: int
    name: str
    owner_id: int
    location: Position
    population: int = 1
    production_queue: Tuple[str, ...] = ()
    food_storage: int = 0
    production_progress: int = 0


@dataclass(frozen=True)
class Unit:
    id: int
    owner_id: int
    unit_type: str
    location: Position
    hp: int = 10
    movement_points: int = 1
    is_automated: bool = False


@dataclass(frozen=True)
class Player:
    id: int
    name: str
    civilization: str
    is_human: bool
    treasury: int
    government: GovernmentType
    known_techs: Tuple[str, ...] = ()
    city_ids: Tuple[int, ...] = ()
    unit_ids: Tuple[int, ...] = ()
