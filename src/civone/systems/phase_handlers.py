"""Default placeholder handlers for each turn phase."""
from __future__ import annotations

from dataclasses import replace
from random import Random
from typing import Callable

from civone.systems.state import GameState
from civone.systems.turns import TurnPhase
from civone.world import TERRAIN_TABLE, City, ResourceType, TerrainType, Unit, WorldMap


class DefaultPhaseHandlers:
    """Registers lightweight placeholder logic for every phase.

    These handlers broadcast informative events to the engine's event bus and simulate
    deterministic RNG churn so later systems (cities, units, etc.) can consume entropy.
    """

    def __init__(self, publisher: Callable[[str, dict[str, object]], None]) -> None:
        self._publish = publisher

    _RESOURCE_YIELDS: dict[ResourceType, tuple[int, int, int]] = {
        ResourceType.NONE: (0, 0, 0),
        ResourceType.WHEAT: (2, 0, 0),
        ResourceType.SILK: (1, 0, 2),
        ResourceType.IRON: (0, 2, 0),
        ResourceType.COAL: (0, 2, 0),
        ResourceType.OIL: (0, 2, 1),
        ResourceType.URANIUM: (0, 3, 2),
    }
    _LAND_PASSABLE = {
        TerrainType.PLAINS,
        TerrainType.GRASSLAND,
        TerrainType.FOREST,
        TerrainType.HILLS,
        TerrainType.TUNDRA,
        TerrainType.DESERT,
        TerrainType.SWAMP,
        TerrainType.RIVER,
        TerrainType.COAST,
    }

    def register(self, register_hook: Callable[[TurnPhase, Callable[[GameState], GameState]], None]) -> None:
        register_hook(TurnPhase.UPKEEP, self._upkeep)
        register_hook(TurnPhase.CITY_PRODUCTION, self._city_production)
        register_hook(TurnPhase.UNIT_ORDERS, self._unit_orders)
        register_hook(TurnPhase.AI_RESOLUTION, self._ai_resolution)
        register_hook(TurnPhase.DIPLOMACY, self._diplomacy)
        register_hook(TurnPhase.CLEANUP, self._cleanup)

    def _rng(self, state: GameState, salt: int) -> Random:
        seed = (state.rng_seed + salt * 7919) % (2**63 - 1)
        if seed == 0:
            seed = 1
        return Random(seed)

    def _finalize_rng(self, state: GameState, rng: Random) -> GameState:
        return replace(state, rng_seed=rng.randint(0, 2**31 - 1))

    def _advisor(self, channel: str, message: str, extra: dict[str, object] | None = None) -> None:
        payload = {"message": message}
        if extra:
            payload.update(extra)
        self._publish(f"advisor.{channel}", payload)

    def _broadcast(self, phase: TurnPhase, message: str) -> None:
        self._publish(
            "engine.phase_report",
            {"phase": phase.name, "message": message},
        )

    def _upkeep(self, state: GameState) -> GameState:
        rng = self._rng(state, salt=11)
        reports: list[str] = []
        updated_players = []
        for player in state.players:
            player_cities = [city for city in state.cities if city.owner_id == player.id]
            trade_income = sum(self._city_yield(city, state.world_map)[2] for city in player_cities)
            maintenance = len(player.unit_ids)
            treasury = max(0, player.treasury + trade_income - maintenance)
            updated_players.append(replace(player, treasury=treasury))
            reports.append(
                f"{player.name}: +{trade_income} trade −{maintenance} upkeep ⇒ {treasury}g"
            )
        summary = "; ".join(reports) if reports else "No factions collecting revenue yet."
        self._broadcast(TurnPhase.UPKEEP, summary)
        self._advisor("economy", summary)
        return self._finalize_rng(state.with_players(tuple(updated_players)), rng)

    def _city_production(self, state: GameState) -> GameState:
        rng = self._rng(state, salt=23)
        world_map = state.world_map
        updated_cities: list[City] = []
        growth_events: list[str] = []
        production_events: list[str] = []
        for city in state.cities:
            food_yield, production_yield, _ = self._city_yield(city, world_map)
            storage = city.food_storage + food_yield
            progress = city.production_progress + production_yield
            population = city.population
            threshold = max(10, 2 * (population**2))
            grew = False
            while storage >= threshold:
                storage -= threshold
                population += 1
                grew = True
                threshold = max(10, 2 * (population**2))
            if grew:
                msg = f"{city.name} expanded to size {population}."
                growth_events.append(msg)
                self._advisor("city", msg, {"city": city.name, "population": population})
            completed = None
            if city.production_queue and progress >= 20:
                progress -= 20
                completed = city.production_queue[0]
                prod_msg = f"{city.name} completed {completed}."
                production_events.append(prod_msg)
                self._advisor("city", prod_msg, {"city": city.name, "project": completed})
            updated_cities.append(
                replace(
                    city,
                    population=population,
                    food_storage=storage,
                    production_progress=progress,
                )
            )
        summary_parts = []
        if growth_events:
            summary_parts.append(growth_events[0])
        if production_events:
            summary_parts.append(production_events[0])
        if not summary_parts:
            summary_parts.append("Cities maintained steady growth.")
        summary = " ".join(summary_parts)
        self._broadcast(TurnPhase.CITY_PRODUCTION, summary)
        return self._finalize_rng(state.with_cities(tuple(updated_cities)), rng)

    def _unit_orders(self, state: GameState) -> GameState:
        rng = self._rng(state, salt=37)
        world_map = state.world_map
        updated_units = []
        movements: list[str] = []
        idle_units = 0
        for unit in state.units:
            if self._should_automate(unit, state):
                new_unit = self._automate_unit(unit, world_map, rng)
                updated_units.append(new_unit)
                if new_unit.location != unit.location:
                    movements.append(
                        f"{unit.unit_type.title()} advanced to ({new_unit.location.x}, {new_unit.location.y})"
                    )
            else:
                updated_units.append(unit)
                idle_units += 1
        if movements:
            for msg in movements:
                self._advisor("units", msg, {"unitCount": len(state.units)})
        if idle_units:
            self._advisor("units", f"{idle_units} unit(s) await your command.")
        summary = movements[0] if movements else "Units holding position."
        self._broadcast(TurnPhase.UNIT_ORDERS, summary)
        return self._finalize_rng(state.with_units(tuple(updated_units)), rng)

    def _ai_resolution(self, state: GameState) -> GameState:
        rng = self._rng(state, salt=47)
        summary = "AI factions reassigning priorities."
        self._broadcast(TurnPhase.AI_RESOLUTION, summary)
        self._advisor("diplomacy", summary)
        return self._finalize_rng(state, rng)

    def _diplomacy(self, state: GameState) -> GameState:
        rng = self._rng(state, salt=59)
        summary = "Envoys exchange pleasantries and minor grievances."
        self._broadcast(TurnPhase.DIPLOMACY, summary)
        return self._finalize_rng(state, rng)

    def _cleanup(self, state: GameState) -> GameState:
        rng = self._rng(state, salt=71)
        summary = "Turn wrap-up complete."
        self._broadcast(TurnPhase.CLEANUP, summary)
        return self._finalize_rng(state, rng)

    # region helpers
    def _city_yield(self, city: City, world_map: WorldMap) -> tuple[int, int, int]:
        center = world_map.tile_at(city.location)
        stats = TERRAIN_TABLE[center.terrain]
        food = stats.food + 2  # intrinsic city center bonus
        production = stats.production + 1
        trade = stats.trade + (1 if center.has_river else 0)
        bonus = self._RESOURCE_YIELDS.get(center.resource, (0, 0, 0))
        food += bonus[0]
        production += bonus[1]
        trade += bonus[2]
        for neighbor in world_map.neighbors(city.location):
            n_stats = TERRAIN_TABLE[neighbor.terrain]
            food += max(0, n_stats.food - 1)
            production += max(0, n_stats.production - 1)
            trade += max(0, n_stats.trade - 1)
            if neighbor.has_river:
                trade += 1
        return food, production, trade

    def _should_automate(self, unit: Unit, state: GameState) -> bool:
        owner = next((player for player in state.players if player.id == unit.owner_id), None)
        if owner is None:
            return False
        if owner.is_human and not unit.is_automated:
            return False
        return True

    def _automate_unit(self, unit: Unit, world_map: WorldMap, rng: Random) -> Unit:
        neighbors = [tile for tile in world_map.neighbors(unit.location) if self._is_passable(tile.terrain)]
        if not neighbors:
            return unit
        tile = rng.choice(neighbors)
        return replace(unit, location=tile.position)

    def _is_passable(self, terrain: TerrainType) -> bool:
        return terrain in self._LAND_PASSABLE

    # endregion
