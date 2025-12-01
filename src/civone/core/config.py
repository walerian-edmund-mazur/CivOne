"""Gameplay and world-generation configuration dataclasses."""
from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

DEFAULT_MAP_WIDTH = 80
DEFAULT_MAP_HEIGHT = 50


@dataclass(frozen=True)
class ClimatePreset:
    """Defines rainfall/temperature profile for world generation."""

    name: str
    rainfall_bias: float  # [-1, 1]
    temperature_bias: float  # [-1, 1]
    barbarian_density: float  # [0, 1]
    description: str = ""

    def clamp(self) -> "ClimatePreset":
        """Return a normalized copy with values clamped inside their ranges."""

        def _clamp(value: float) -> float:
            return max(-1.0, min(1.0, value))

        return ClimatePreset(
            name=self.name,
            rainfall_bias=_clamp(self.rainfall_bias),
            temperature_bias=_clamp(self.temperature_bias),
            barbarian_density=max(0.0, min(1.0, self.barbarian_density)),
            description=self.description,
        )


@dataclass(frozen=True)
class DifficultyPreset:
    """Encapsulates economy/combat modifiers for AI/player."""

    name: str
    production_modifier: float  # multiplier applied to AI production
    trade_modifier: float
    aggression_bias: float  # [-1, 1]
    description: str = ""


@dataclass(frozen=True)
class GameConfig:
    """High-level knobs used by the deterministic engine."""

    seed: int
    map_width: int = DEFAULT_MAP_WIDTH
    map_height: int = DEFAULT_MAP_HEIGHT
    wrap_x: bool = True
    wrap_y: bool = False
    climate: ClimatePreset = ClimatePreset("Temperate", 0.0, 0.0, 0.35)
    difficulty: DifficultyPreset = DifficultyPreset(
        name="Prince", production_modifier=1.1, trade_modifier=1.1, aggression_bias=0.0
    )

    DEFAULTS: ClassVar["GameConfig"]

    @classmethod
    def default(cls, seed: int) -> "GameConfig":
        return cls(seed=seed)


GameConfig.DEFAULTS = GameConfig.default(seed=42)
