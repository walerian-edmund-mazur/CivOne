"""Lightweight pub/sub bus for engine ↔ UI communication."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import DefaultDict, Dict, List, Protocol


@dataclass(frozen=True)
class GameEvent:
    """Immutable event payload broadcast across the engine."""

    topic: str
    payload: Dict[str, object]


class EventHandler(Protocol):
    def __call__(self, event: GameEvent) -> None: ...


class EventBus:
    """Simple topic-based event bus.

    This abstraction will eventually be replaced by a more robust message queue, but for the
    prototype it provides deterministic dispatch and straightforward subscription management.
    """

    def __init__(self) -> None:
        self._subscribers: DefaultDict[str, List[EventHandler]] = defaultdict(list)

    def subscribe(self, topic: str, handler: EventHandler) -> None:
        if handler not in self._subscribers[topic]:
            self._subscribers[topic].append(handler)

    def unsubscribe(self, topic: str, handler: EventHandler) -> None:
        if handler in self._subscribers[topic]:
            self._subscribers[topic].remove(handler)

    def publish(self, topic: str, payload: Dict[str, object] | None = None) -> None:
        event = GameEvent(topic=topic, payload=payload or {})
        for handler in list(self._subscribers.get(topic, [])):
            handler(event)
