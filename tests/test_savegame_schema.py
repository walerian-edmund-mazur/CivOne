import msgpack

from civone.core.config import GameConfig
from civone.engine import CivEngine
from civone.io import SaveGame
from civone.io.persistence import VERSION


def test_savegame_payload_has_new_fields() -> None:
    config = GameConfig.default(seed=2025)
    engine = CivEngine(config)
    payload = msgpack.unpackb(SaveGame(engine.state).to_bytes(), raw=False)

    assert payload["version"] == VERSION
    assert len(payload.get("starts", [])) == len(engine.state.start_positions)

    for city in payload.get("cities", []):
        assert "food" in city
        assert "prod" in city

    for unit in payload.get("units", []):
        assert "auto" in unit
