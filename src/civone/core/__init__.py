"""Core utilities such as configuration and event bus."""

from .config import ClimatePreset, DifficultyPreset, GameConfig
from .events import EventBus, GameEvent
from .logger import attach_console_logger

__all__ = [
    "GameConfig",
    "ClimatePreset",
    "DifficultyPreset",
    "EventBus",
    "GameEvent",
    "attach_console_logger",
]
