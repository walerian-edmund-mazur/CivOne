from hypothesis import given, settings
from hypothesis import strategies as st

from civone.core.config import GameConfig
from civone.world import ResourceType, TerrainType
from civone.world.mapgen import MapGenerator

_RESOURCE_RULES = {
    ResourceType.WHEAT: {TerrainType.PLAINS, TerrainType.GRASSLAND},
    ResourceType.SILK: {TerrainType.FOREST},
    ResourceType.IRON: {TerrainType.HILLS},
    ResourceType.COAL: {TerrainType.MOUNTAINS},
    ResourceType.OIL: {TerrainType.DESERT, TerrainType.SWAMP},
    ResourceType.URANIUM: {TerrainType.TUNDRA},
}


@settings(max_examples=15, deadline=None)
@given(st.integers(min_value=0, max_value=10_000))
def test_start_positions_are_distinct_and_on_land(seed: int) -> None:
    config = GameConfig.default(seed=seed)
    generated = MapGenerator(config, num_players=2).generate()

    assert len(generated.start_positions) >= 2
    unique = {(pos.x, pos.y) for pos in generated.start_positions}
    assert len(unique) == len(generated.start_positions)

    for pos in generated.start_positions:
        tile = generated.world_map.tile_at(pos)
        assert tile.terrain not in (TerrainType.OCEAN, TerrainType.ICE)


@settings(max_examples=15, deadline=None)
@given(st.integers(min_value=0, max_value=10_000))
def test_specials_spawn_on_expected_terrain(seed: int) -> None:
    config = GameConfig.default(seed=seed)
    generated = MapGenerator(config, num_players=2).generate()

    for tile in generated.world_map.iter_tiles():
        if tile.resource is ResourceType.NONE:
            continue
        assert tile.resource in _RESOURCE_RULES
        assert tile.terrain in _RESOURCE_RULES[tile.resource]
