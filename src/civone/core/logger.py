"""Developer-friendly console logging hooks."""
from __future__ import annotations

from civone.core.events import EventBus, GameEvent


def attach_console_logger(event_bus: EventBus) -> None:
    """Subscribe to key engine topics and print succinct messages."""

    def _printer(event: GameEvent) -> None:
        payload = " ".join(f"{k}={v}" for k, v in event.payload.items())
        print(f"[{event.topic}] {payload}")

    for topic in ("engine.phase_changed", "engine.phase_report"):
        event_bus.subscribe(topic, _printer)
