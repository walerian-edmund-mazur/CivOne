"""Game state dataclasses used by the deterministic engine."""
from __future__ import annotations

from dataclasses import dataclass, replace

from civone.core.config import GameConfig
from civone.world import City, Player, Position, Unit, WorldMap

from .turns import TurnPhase


@dataclass(frozen=True)
class GameState:
    """Snapshot of the full world for a single turn & phase."""

    config: GameConfig
    world_map: WorldMap
    players: tuple[Player, ...] = ()
    cities: tuple[City, ...] = ()
    units: tuple[Unit, ...] = ()
    turn_number: int = 0
    phase: TurnPhase = TurnPhase.UPKEEP
    rng_seed: int = 0
    start_positions: tuple[Position, ...] = ()

    def with_world_map(self, world_map: WorldMap) -> "GameState":
        return replace(self, world_map=world_map)

    def with_players(self, players: tuple[Player, ...]) -> "GameState":
        return replace(self, players=players)

    def with_cities(self, cities: tuple[City, ...]) -> "GameState":
        return replace(self, cities=cities)

    def with_units(self, units: tuple[Unit, ...]) -> "GameState":
        return replace(self, units=units)

    def with_phase(self, phase: TurnPhase) -> "GameState":
        return replace(self, phase=phase)

    def next_turn(self) -> "GameState":
        return replace(self, turn_number=self.turn_number + 1, phase=TurnPhase.UPKEEP)

    def with_start_positions(self, start_positions: tuple[Position, ...]) -> "GameState":
        return replace(self, start_positions=start_positions)
