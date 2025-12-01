from civone.core.config import GameConfig
from civone.engine import CivEngine
from civone.io import SaveGame


def test_savegame_roundtrip() -> None:
    config = GameConfig.default(seed=99)
    engine = CivEngine(config)
    data = SaveGame(engine.state).to_bytes()
    restored = SaveGame.from_bytes(data, config)

    assert restored.state.players == engine.state.players
    assert restored.state.cities == engine.state.cities
    assert restored.state.units == engine.state.units
    assert restored.state.world_map.width == engine.state.world_map.width
    assert restored.state.start_positions == engine.state.start_positions
