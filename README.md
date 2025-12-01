# CivOne Proof-of-Concept Menu

This repository contains a lightweight proof-of-concept (PoC) desktop application showcasing the main menu experience for the planned Sid Meier's Civilization I Python remake. It uses **PySide6** (Qt for Python) to render a stylized menu that mirrors the nostalgic tone while layering in modern UX touches.

## Features
- Frameless-style gradient background evocative of the classic starfield intro.
- Prominent project title + tagline pulled from the full specification in `docs/civ1_python_spec.md`.
- Primary call-to-action buttons (New Campaign, Continue Journey, Load Save, Settings, Exit) with contextual descriptions.
- Status ribbon that reflects the most recent menu interaction, simulating advisor chatter.
- Keyboard shortcuts (Enter to activate focused button, Esc to close) inherited from Qt widgets.

### Engine prototype (new)
- Deterministic world generator (`civone.world.mapgen.MapGenerator`) honoring climate presets and resource tables.
- Core domain model for tiles, terrains, and immutable `WorldMap` snapshots.
- Turn sequencing utilities (`civone.systems.turns.TurnController`) with hook registration per phase.
- High-level `CivEngine` orchestrator creating the map, maintaining `GameState`, emitting phase-change events, and loading default placeholder handlers.
- Msgpack-backed `SaveGame` scaffolding ready for future persistence work.

## Getting Started

### 1. Create & activate a virtual environment (recommended)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies
```powershell
pip install -e .
```

### 3. Run the menu mock-up
```powershell
python -m civone_poc.main_menu
```

Alternatively, after installing you can use the entry point:
```powershell
civone-menu
```

### 4. Smoke-test the engine shell
```powershell
python examples/engine_smoke.py
```

You should see console logging from the default phase handlers (via `attach_console_logger`).

## Repository Layout
```
├── docs/
│   └── civ1_python_spec.md   # Full product + technical specification
├── src/
│   └── civone_poc/
│       ├── __init__.py
│       └── main_menu.py      # PySide6 PoC application
├── pyproject.toml            # Project metadata & dependencies
└── README.md                 # This guide
```

## Next Steps
- Flesh out secondary screens (settings modal, load-game browser) using the same component palette.
- Wire menu actions into placeholder game states to smoke-test the turn engine shell.
- Add automated UI tests via `pytest-qt` to guard against regressions as layouts evolve.

Refer to `docs/civ1_python_spec.md` for the comprehensive vision, system design, and roadmap.
