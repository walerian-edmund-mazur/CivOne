# Sid Meier's Civilization I — Python Desktop Remake Specification

> Comprehensive product, design, and technical blueprint for recreating the original Civilization (1991) experience as a modern, cross-platform Python desktop application while remaining faithful to the feel, pacing, and aesthetics of the source material.

---

## 0. Assumptions & Constraints
- **Scope**: Faithful remake of Civilization I core loop (4000 BC – 2100 AD) with quality-of-life upgrades (resolution-independent UI, accessibility, mod hooks). No networked multiplayer in v1.0.
- **Platforms**: Windows 10/11 primary, macOS 14+, and modern Linux desktops with X11/Wayland secondary. Target 60 FPS on 1080p displays with integrated GPUs.
- **Team profile**: 3–5 engineers, 1 technical artist, 1 UX/UI designer, 1 producer.
- **Licensing**: New assets inspired by classic look; no reuse of original copyrighted art/audio. Ensure compatibility with GPL/LGPL dependencies; ship under custom OSS or proprietary license TBD.
- **Python runtime**: CPython 3.12+ with optional PyPy support once performance validated.

---

## 1. Vision & Success Criteria
| Goal | Success Metric |
| --- | --- |
| Nostalgic authenticity | >90% of surveyed legacy players rate "feels like Civ I" 4/5+. |
| Approachability | New-player tutorial completion rate >80% without external references. |
| Stability | <0.1% crash rate over 10,000 automated turns. |
| Mod-friendliness | Ability to load custom rulesets without code changes; sample mod shipped. |

Key pillars: **historical sandbox**, **transparent systems**, **lean desktop footprint**, **tool-assisted modding**.

---

## 2. Gameplay Requirements
### 2.1 Core Turn Loop
1. Player decisions (city management, unit orders, diplomacy).
2. Resolution phase (movement, combat, growth, production, research).
3. AI turns executed sequentially.
4. Upkeep & events.

### 2.2 Victory & Loss Conditions
- **Space Race**: build and launch spaceship with configurable components; travel time determined by engine + habitation modules.
- **Domination**: eliminate all rival civilizations.
- **Score**: final year (2100 AD) best score wins.
- **Loss**: capital capture (optionally toggleable), civil disorder (if city ≥ size 8 rioting for 8 turns), or failure to launch spaceship before another civ arrives.

### 2.3 Map & World Generation
- Grid: 80×50 default cylindrical map, wrap on X-axis, optional polar icecaps.
- Terrain types: ocean, coast, plains, grassland, forest, hills, mountains, tundra, desert, swamp, rivers.
- Resources (specials): wheat, silk, coal, iron, oil, uranium; seeded via Perlin noise with injective RNG per seed.
- Climate presets: Arid, Temperate, Wet. Difficulty affects barbarian nest density.

### 2.4 Civilizations & Leaders
- Minimum 14 classic civs (Aztecs, Babylonians, Egyptians, etc.) each with:
  - Starting techs
  - AI personality tuple (aggression, expansionism, scientific bias, trade bias)
  - Palace art layers (vector-based assets for scaling)

### 2.5 Technology Tree
- Directed acyclic graph (DAG) with 71 techs mirroring original tree; add metadata for UI ordering.
- Research cost formula: $$C_{tech} = \,\text{base}\_C \times (1 + 0.2 (n_{owned} - n_{era\_avg}))$$
- Optional future tech loop for scoring.

### 2.6 Units & Combat
- 28 unit classes with attributes (attack, defense, movement, hp, cost, prerequisites, abilities).
- Combat resolution uses blended deterministic+RNG formula:
  $$P_{win} = \frac{A_{eff}}{A_{eff} + D_{eff}} \times (1 - r) + r \times U(0,1)$$
  where $A_{eff} = A \cdot (1 + B_{terrain} + B_{veteran})$.
- Veteran status increments via barracks or 3 combat wins.
- Naval & air support rules align with Civ I.

### 2.7 Cities & Economy
- Population growth via food surplus: $$\Delta pop = \begin{cases}1 & \text{if } Food_{stored} \geq 2 \cdot Pop^2 \\ 0 & \text{otherwise}\end{cases}$$
- Production queue with rush-buy mechanics and corruption/waste scaling by distance-to-palace + government type.
- City improvements replicate original list; maintenance cost tracked per turn.

### 2.8 Diplomacy & AI Personalities
- Leader attitudes tracked on [-100, 100]; thresholds trigger war/peace/trade options.
- Treaties: peace, alliance, ceasefire, tribute, tech exchange, map trade (QoL addition).
- Advisors produce textual recommendations aligning with Civ I council tone.

### 2.9 Random Events & Barbarian Activity
- Hut outcomes (tech, unit, gold, barbarians) weighted by difficulty.
- Barbarian uprising logic triggered when avg civ progress > Industrial era.
- Optional disasters (earthquakes, plagues) toggleable in advanced settings.

---

## 3. Systems Design
### 3.1 Map Generation Pipeline
1. Seed RNG with 64-bit hash of world seed + difficulty + climate.
2. Generate heightmap via layered Perlin noise.
3. Apply temperature & rainfall maps → biome classification.
4. Place specials using Poisson disk sampling per biome.
5. Add rivers using cubic Bézier paths following downhill gradient.
6. Validate starting positions (min distance, access to fresh water, balanced specials).

### 3.2 Turn Engine
- **Scheduler**: event queue sorted by turn+phase.
- **Phases**: upkeep → city production → unit orders → AI resolution → diplomacy popups → UI cleanup.
- **Undo buffer**: 1-step undo for accidental unit moves (QoL feature, optional for Ironman).

### 3.3 City Manager
- Worker assignment grid with drag-and-drop.
- Production queue supports chaining (shift-click) and automation macros.
- Governor AI (optional) toggles for growth/military/economic focus.

### 3.4 Research Planner
- Tech tree view (radial or column). Queue multiple techs. Tutorial overlay explains dependencies.

### 3.5 Diplomacy System
- Conversation scripting via YAML templates referencing dynamic variables (power ratios, treaties, grudges).
- Trade deals serialized for renegotiation reminders.

### 3.6 Advisors & Notifications
- Four advisor personas (Domestic, Military, Foreign, Science) triggered by heuristics.
- Notification center with filters replaces modal popups, but allows "classic mode".

---

## 4. Technical Architecture
### 4.1 Stack Overview
| Layer | Technology |
| --- | --- |
| UI | PySide6 (Qt for Python), QML overlays for animations |
| Rendering | QPainter + OpenGL viewport for map; Pillow for asset transforms |
| Audio | pygame.mixer or miniaudio bindings |
| Data | pydantic models, SQLite (APS) for persistent data, msgpack for saves |
| Scripting | Embedded Python sandbox for mods (restricted via `ast` analysis) |

### 4.2 Module Breakdown
| Module | Responsibilities |
| --- | --- |
| `core.config` | Settings loading, feature flags, localization toggles |
| `core.event_bus` | Pub/sub for UI ↔ engine communication |
| `world.mapgen` | Terrain creation, resource placement, starting location validation |
| `world.entities` | Tiles, units, improvements, fog of war |
| `systems.city` | Food/production/trade simulation, governor logic |
| `systems.tech` | Research progression, prerequisites, cost scaling |
| `systems.diplomacy` | AI attitudes, treaties, negotiations |
| `systems.ai` | Strategic + tactical layers, barbarians, advisors |
| `ui.shell` | Main window, layout manager, responsive scaling |
| `ui.widgets` | Map view, city screen, advisors, diplomacy modals |
| `io.persistence` | Save/load, autosaves, replays |
| `tooling.modkit` | Data schema validation, mod packaging, CLI tool |

### 4.3 Data Flow
1. UI dispatches intent → event bus.
2. Engine mutates immutable game state snapshot via command-handlers.
3. State diff published; UI subscribes to render minimal updates.
4. Persistence layer listens for checkpoint events to autosave.

### 4.4 Concurrency Model
- Single-threaded deterministic core for reproducibility.
- Background threads allowed for asset decoding, AI precomputation (futures), and analytics logging using `concurrent.futures.ThreadPoolExecutor`.
- Deterministic lockstep ensured by copying RNG seeds into event payloads.

### 4.5 Configuration & Modding
- Declarative YAML/JSON files for:
  - Unit definitions
  - Terrain tables
  - Tech tree nodes
  - Difficulty presets
- Mods packaged as zip bundles with manifest; loaded via `tooling.modkit`. Safe evaluation enforced with `RestrictedPython` policies.

---

## 5. Desktop UX & Visual Design
- **Window system**: Frameless Qt window with menu bar, resizable to 4:3, 16:9, ultrawide.
- **Themes**: Classic (pixel-art accurate) and Modern (HD assets). Theme switch runtime.
- **Input**: Mouse primary, keyboard shortcuts (configurable). Controller support deferred.
- **Accessibility**: Color-blind palette, scalable fonts, screen-reader labels, toggle animation intensity.
- **Tutorialization**: Interactive advisor overlays, guided first 50 turns scenario.

### 5.1 Key Screens
1. **World View**: Map canvas, mini-map, status ribbon, info panel.
2. **City Screen**: Production panel, citizen assignment, growth chart.
3. **Advisors**: Tabbed interface with historical quotes.
4. **Tech Tree**: Zoomable graph with queue interactions.
5. **Diplomacy Table**: Multi-civ overview, treaties, relationship graph.

### 5.2 Art Direction
- Pixel-art base at 320×200, upscaled via xBRZ-like shader for Classic theme.
- Modern theme uses vector redraws; maintain silhouette fidelity.
- Weather overlays (rain, snow) optional for immersion.

### 5.3 Audio Direction
- Procedural music layers (ancient, medieval, industrial, modern) built with open-source soundfonts.
- Sound cues for unit orders, combat, notifications; volume mix presets.

---

## 6. Artificial Intelligence Specification
### 6.1 Strategic Layer
- Weighted goal system: expansion, military, science, diplomacy.
- Planner solves knapsack-like resource allocation each turn.

### 6.2 Tactical Layer
- A* pathfinding with terrain-based cost modifiers and zone-of-control rules.
- Combat odds calculation uses formula above; AI simulates $n=20$ Monte Carlo battles before committing.

### 6.3 Difficulty Scaling
| Level | Bonuses | Behavior |
| --- | --- | --- |
| Chieftain | Player +25% production | AI passive, slow expansion |
| Warlord | None | Baseline personality |
| Prince | AI +10% trade | Balanced |
| King | AI +20% production, cheaper research | Aggressive reaction to proximity |
| Emperor | AI +30% everything, instant contact | Ruthless, frequent sneak attacks |

### 6.4 Barbarian AI
- Independent faction with simplified rules. Spawns from camps near fog edges.
- Uses swarm behavior targeting weakest nearby city.

---

## 7. Data & Persistence
### 7.1 Save Game Format
- Container: msgpack file with header magic `CIVP` + version.
- Contains:
  - Metadata (seed, turn, difficulty, ruleset hash)
  - Player states (cities, units, techs, diplomacy)
  - Map snapshot (tiles, fog, resources)
  - Replay log (commands) for deterministic replays
- Compression: zstandard level 6; optional encryption for Ironman mode.

### 7.2 Analytics & Telemetry (Optional, opt-in)
- Collect anonymized session stats (turn time, crashes) via local queue + batch upload.

### 7.3 Local Storage Layout
```
~/Documents/CivOne/
  saves/
  mods/
  screenshots/
  logs/
```

---

## 8. Performance & Quality Targets
- 60 FPS world rendering on Intel UHD 620.
- Turn processing < 2 seconds at 200 turns on Huge map, 7 AI civs.
- Memory budget < 750 MB peak.
- Load/Save < 8 seconds.

Optimization levers: tile chunk caching, lazy UI rerenders, profiling via `py-spy`, optional Cython for hot loops (pathfinding, combat simulations).

---

## 9. Testing Strategy
| Test Type | Coverage |
| --- | --- |
| Unit tests | Map gen, combat resolution, growth formulas |
| Property tests | RNG reproducibility, save/load roundtrips |
| Integration | Full turn execution, diplomacy negotiation chain |
| Visual regression | Screenshot diffing per UI screen |
| AI harness | 10,000-turn automated matches to detect stalemates |
| Performance | Profiling CI job pre-release |

Tooling: `pytest`, `hypothesis`, `pytest-qt`, headless Qt via xvfb for CI.

---

## 10. Tooling, Build, & DevOps
- **Dependency manager**: `uv` or `poetry` (preferred) with lockfile committed.
- **Code quality**: `ruff`, `mypy`, `black` (line length 100), `pre-commit` hooks.
- **Build**: PyInstaller one-file bundles per OS; sign Windows builds with Authenticode.
- **CI**: GitHub Actions matrix (Windows, Ubuntu, macOS) running lint + tests + packaging + artifact upload.
- **Crash reporting**: Sentry SDK with offline queue.

---

## 11. Deployment & Distribution
1. Beta via itch.io with auto-updater (Sparkle for macOS, WinSparkle).
2. Steam release optional; integrate Steamworks overlay after v1.1.
3. Provide portable ZIP builds for offline distribution.
4. Documentation site (MkDocs) hosting manual, modding guide, API reference.

---

## 12. Roadmap & Milestones
| Milestone | Duration | Scope |
| --- | --- | --- |
| M0: Prototype | 6 weeks | Map rendering, unit movement sandbox, save/load scaffold |
| M1: Core Loop | 10 weeks | City growth, production, combat, AI stub, UI shell | 
| M2: Feature Complete | 12 weeks | Diplomacy, tech tree, advisors, audio, localization |
| M3: Beta | 8 weeks | Balancing, modding kit, tutorials, telemetry |
| Launch (Gold) | 4 weeks | Optimization, platform certification, marketing assets |
| Post-launch 1.1 | 6 weeks | Scenario editor, partial multiplayer groundwork |

Dependencies tracked via Jira/Linear; each milestone finished with stability sprint + community playtest.

---

## 13. Risk Register
| Risk | Probability | Impact | Mitigation |
| --- | --- | --- | --- |
| Performance bottlenecks in Python | Medium | High | Profile early, isolate hotspots, Cython/Rust extensions |
| Legal/IP conflicts | Low | High | Commission original art/audio, consult legal counsel |
| UI scaling regressions | Medium | Medium | Automated visual diff tests, responsive design tokens |
| Save corruption | Low | High | Checksums, versioned schema, recovery tool |
| Scope creep (multiplayer) | High | Medium | Lock backlog per milestone, publish public roadmap |

---

## 14. Future Enhancements (Post v1.0)
- Hot-seat multiplayer and PBEM.
- Scenario editor with drag-and-drop map painter.
- Workshop-style mod browser.
- Cloud saves + cross-device sync.
- Achievements + analytics-driven hints.

---

## 15. References & Inspirations
- Civilization I DOS manual (1991).
- "Sid Meier's Memoir!" design anecdotes.
- Open-source projects: Freeciv, C-Evo (for mod format ideas only).
- Qt Design Guidelines, WCAG 2.1 AA accessibility requirements.

---

## 16. Open Questions
1. Should we support dual rendering pipelines (Qt Widgets vs QML-only) for maintainability?
2. Is there appetite for cloud-based leaderboards/scoring competitions?
3. Preferred mod scripting sandbox level (data-only vs limited Python API)?

---

*Document version 0.1. Generated November 21, 2025.*
