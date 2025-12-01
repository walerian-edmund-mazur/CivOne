"""Turn sequencing utilities."""
from __future__ import annotations

from enum import Enum, auto
from typing import Callable, Dict, Tuple

if False:  # pragma: no cover - import guarded to avoid circular refs at runtime
    from .state import GameState


class TurnPhase(Enum):
    UPKEEP = auto()
    CITY_PRODUCTION = auto()
    UNIT_ORDERS = auto()
    AI_RESOLUTION = auto()
    DIPLOMACY = auto()
    CLEANUP = auto()


PHASE_SEQUENCE: Tuple[TurnPhase, ...] = (
    TurnPhase.UPKEEP,
    TurnPhase.CITY_PRODUCTION,
    TurnPhase.UNIT_ORDERS,
    TurnPhase.AI_RESOLUTION,
    TurnPhase.DIPLOMACY,
    TurnPhase.CLEANUP,
)


class TurnController:
    """Deterministic phase advance + hook dispatch."""

    def __init__(self) -> None:
        self._hooks: Dict[TurnPhase, list[Callable[["GameState"], "GameState"]]] = {
            phase: [] for phase in PHASE_SEQUENCE
        }

    def register_hook(self, phase: TurnPhase, handler: Callable[["GameState"], "GameState"]) -> None:
        if handler not in self._hooks[phase]:
            self._hooks[phase].append(handler)

    def advance(self, state: "GameState") -> "GameState":
        phase_index = PHASE_SEQUENCE.index(state.phase)
        current_state = state
        for handler in self._hooks[state.phase]:
            current_state = handler(current_state)

        if phase_index + 1 < len(PHASE_SEQUENCE):
            return current_state.with_phase(PHASE_SEQUENCE[phase_index + 1])
        return current_state.next_turn()

    def run_until(self, state: "GameState", target_phase: TurnPhase) -> "GameState":
        current = state
        while current.phase != target_phase:
            current = self.advance(current)
        return current

    def full_turn(self, state: "GameState") -> "GameState":
        current = state
        for _ in PHASE_SEQUENCE:
            current = self.advance(current)
        return current
