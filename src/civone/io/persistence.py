"""Msgpack-based save/load scaffolding."""
from __future__ import annotations

from dataclasses import dataclass

import msgpack

from civone.core import GameConfig
from civone.systems import GameState, TurnPhase
from civone.world import (
    City,
    GovernmentType,
    Player,
    Position,
    ResourceType,
    TerrainType,
    Tile,
    Unit,
    WorldMap,
)

MAGIC = b"CIVP"
VERSION = 3


def _tile_to_dict(tile: Tile) -> dict[str, object]:
    return {
        "x": tile.position.x,
        "y": tile.position.y,
        "terrain": tile.terrain.value,
        "resource": tile.resource.value,
        "river": tile.has_river,
    }


def _tile_from_dict(data: dict[str, object]) -> Tile:
    return Tile(
        position=Position(int(data["x"]), int(data["y"])),
        terrain=TerrainType(data["terrain"]),
        resource=ResourceType(data.get("resource", "none")),
        has_river=bool(data.get("river", False)),
    )


def _city_to_dict(city: City) -> dict[str, object]:
    return {
        "id": city.id,
        "name": city.name,
        "owner": city.owner_id,
        "x": city.location.x,
        "y": city.location.y,
        "pop": city.population,
        "queue": list(city.production_queue),
        "food": city.food_storage,
        "prod": city.production_progress,
    }


def _city_from_dict(data: dict[str, object]) -> City:
    return City(
        id=int(data["id"]),
        name=str(data["name"]),
        owner_id=int(data["owner"]),
        location=Position(int(data["x"]), int(data["y"])),
        population=int(data.get("pop", 1)),
        production_queue=tuple(str(it) for it in data.get("queue", [])),
        food_storage=int(data.get("food", 0)),
        production_progress=int(data.get("prod", 0)),
    )


def _unit_to_dict(unit: Unit) -> dict[str, object]:
    return {
        "id": unit.id,
        "owner": unit.owner_id,
        "type": unit.unit_type,
        "x": unit.location.x,
        "y": unit.location.y,
        "hp": unit.hp,
        "mp": unit.movement_points,
        "auto": unit.is_automated,
    }


def _unit_from_dict(data: dict[str, object]) -> Unit:
    return Unit(
        id=int(data["id"]),
        owner_id=int(data["owner"]),
        unit_type=str(data["type"]),
        location=Position(int(data["x"]), int(data["y"])),
        hp=int(data.get("hp", 10)),
        movement_points=int(data.get("mp", 1)),
        is_automated=bool(data.get("auto", False)),
    )


def _player_to_dict(player: Player) -> dict[str, object]:
    return {
        "id": player.id,
        "name": player.name,
        "civ": player.civilization,
        "human": player.is_human,
        "treasury": player.treasury,
        "government": player.government.value,
        "techs": list(player.known_techs),
        "cities": list(player.city_ids),
        "units": list(player.unit_ids),
    }


def _player_from_dict(data: dict[str, object]) -> Player:
    return Player(
        id=int(data["id"]),
        name=str(data["name"]),
        civilization=str(data.get("civ", "Unknown")),
        is_human=bool(data.get("human", False)),
        treasury=int(data.get("treasury", 0)),
        government=GovernmentType(data.get("government", GovernmentType.DESPOTISM.value)),
        known_techs=tuple(str(t) for t in data.get("techs", [])),
        city_ids=tuple(int(cid) for cid in data.get("cities", [])),
        unit_ids=tuple(int(uid) for uid in data.get("units", [])),
    )


@dataclass
class SaveGame:
    state: GameState

    def to_bytes(self) -> bytes:
        payload = {
            "magic": MAGIC,
            "version": VERSION,
            "seed": self.state.config.seed,
            "turn": self.state.turn_number,
            "phase": self.state.phase.name,
            "map": [_tile_to_dict(tile) for tile in self.state.world_map.iter_tiles()],
            "cities": [_city_to_dict(city) for city in self.state.cities],
            "units": [_unit_to_dict(unit) for unit in self.state.units],
            "players": [_player_to_dict(player) for player in self.state.players],
            "starts": [
                {"x": pos.x, "y": pos.y}
                for pos in self.state.start_positions
            ],
        }
        return msgpack.packb(payload, use_bin_type=True)

    @classmethod
    def from_bytes(cls, data: bytes, config: GameConfig) -> "SaveGame":
        unpacked = msgpack.unpackb(data, raw=False)
        if unpacked.get("magic") != MAGIC:
            raise ValueError("Invalid save header")
        phase = TurnPhase[unpacked["phase"]]
        tiles = [_tile_from_dict(entry) for entry in unpacked["map"]]
        cities = tuple(_city_from_dict(entry) for entry in unpacked.get("cities", []))
        units = tuple(_unit_from_dict(entry) for entry in unpacked.get("units", []))
        players = tuple(_player_from_dict(entry) for entry in unpacked.get("players", []))
        starts = tuple(
            Position(int(entry["x"]), int(entry["y"]))
            for entry in unpacked.get("starts", [])
        )
        world_map = WorldMap(
            width=config.map_width,
            height=config.map_height,
            tiles=tiles,
            wrap_x=config.wrap_x,
            wrap_y=config.wrap_y,
        )
        state = GameState(
            config=config,
            world_map=world_map,
            players=players,
            cities=cities,
            units=units,
            turn_number=int(unpacked["turn"]),
            phase=phase,
            rng_seed=config.seed,
            start_positions=starts,
        )
        return SaveGame(state)
