from civone.core.config import GameConfig
from civone.world.mapgen import MapGenerator


def test_mapgen_deterministic_seed() -> None:
    config = GameConfig.default(seed=1234)
    generated_a = MapGenerator(config, num_players=2).generate()
    generated_b = MapGenerator(config, num_players=2).generate()

    map_a = generated_a.world_map
    map_b = generated_b.world_map

    terrains_a = [tile.terrain for tile in map_a.iter_tiles()]
    terrains_b = [tile.terrain for tile in map_b.iter_tiles()]

    assert terrains_a == terrains_b
    assert any(tile.has_river for tile in map_a.iter_tiles())
    assert generated_a.start_positions == generated_b.start_positions
    assert len(generated_a.start_positions) >= 2
