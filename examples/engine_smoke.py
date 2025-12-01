"""Minimal harness to demonstrate the CivEngine bootstrap."""
from civone.core import GameConfig, attach_console_logger
from civone.engine import CivEngine


def main() -> None:
    engine = CivEngine(GameConfig.default(seed=1337))
    attach_console_logger(engine.event_bus)
    print(f"Turn {engine.state.turn_number} on a {engine.world_map.width}x{engine.world_map.height} world")
    engine.advance_phase()
    print("Advanced to phase:", engine.state.phase.name)


if __name__ == "__main__":  # pragma: no cover
    main()
