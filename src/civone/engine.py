"""High-level orchestrator that ties config, worldgen, and turn control together."""
from __future__ import annotations

from typing import Callable

from civone.core import EventBus, GameConfig
from civone.systems import DefaultPhaseHandlers, GameState, TurnController, TurnPhase
from civone.systems.turns import PHASE_SEQUENCE
from civone.world import City, GovernmentType, Player, Position, Unit, WorldMap
from civone.world.mapgen import MapGenerator


class CivEngine:
    """Owns the canonical `GameState` and advances phases deterministically."""

    def __init__(
        self,
        config: GameConfig,
        event_bus: EventBus | None = None,
        register_default_handlers: bool = True,
    ) -> None:
        self.config = config
        self.event_bus = event_bus or EventBus()
        self.turns = TurnController()
        generated_world = MapGenerator(config, num_players=2).generate()
        world_map = generated_world.world_map
        start_positions = generated_world.start_positions
        players, cities, units = self._bootstrap_empires(world_map, start_positions)
        self.state = GameState(
            config=config,
            world_map=world_map,
            players=players,
            cities=cities,
            units=units,
            turn_number=0,
            phase=TurnPhase.UPKEEP,
            rng_seed=config.seed,
            start_positions=start_positions,
        )
        if register_default_handlers:
            DefaultPhaseHandlers(self._publish).register(self.turns.register_hook)

    def on_phase(self, phase: TurnPhase, handler: Callable[[GameState], GameState]) -> None:
        self.turns.register_hook(phase, handler)

    def advance_phase(self) -> GameState:
        self.state = self.turns.advance(self.state)
        self._publish(
            "engine.phase_changed",
            {"turn": self.state.turn_number, "phase": self.state.phase.name},
        )
        return self.state

    def advance_turn(self) -> GameState:
        for _ in PHASE_SEQUENCE:
            self.advance_phase()
        return self.state

    @property
    def world_map(self) -> WorldMap:
        return self.state.world_map

    def _publish(self, topic: str, payload: dict[str, object]) -> None:
        self.event_bus.publish(topic, payload)

    # region bootstrap helpers
    def _bootstrap_empires(
        self,
        world_map: WorldMap,
        start_positions: tuple[Position, ...],
    ) -> tuple[tuple[Player, ...], tuple[City, ...], tuple[Unit, ...]]:
        capital_position = (
            start_positions[0]
            if start_positions
            else Position(world_map.width // 2, world_map.height // 2)
        )
        city = City(id=1, name="Founding City", owner_id=1, location=capital_position)
        settler = Unit(id=1, owner_id=1, unit_type="settler", location=capital_position, movement_points=2)
        ai_start = (
            start_positions[1]
            if len(start_positions) > 1
            else Position(
                (capital_position.x + 5) % world_map.width,
                max(0, capital_position.y - 4),
            )
        )
        human = Player(
            id=1,
            name="Player One",
            civilization="Custom",
            is_human=True,
            treasury=50,
            government=GovernmentType.DESPOTISM,
            known_techs=("Pottery",),
            city_ids=(city.id,),
            unit_ids=(settler.id,),
        )
        ai_unit = Unit(
            id=2,
            owner_id=2,
            unit_type="scout",
            location=ai_start,
            movement_points=2,
            is_automated=True,
        )
        ai = Player(
            id=2,
            name="Babylonian Envoys",
            civilization="Babylon",
            is_human=False,
            treasury=60,
            government=GovernmentType.DESPOTISM,
            known_techs=(),
            unit_ids=(ai_unit.id,),
        )
        return (human, ai), (city,), (settler, ai_unit)

    # endregion
