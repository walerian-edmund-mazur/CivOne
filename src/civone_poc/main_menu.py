"""PySide6-based main menu mock-up for the CivOne remake."""
from __future__ import annotations

import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from civone.core import GameConfig, GameEvent
from civone.engine import CivEngine


@dataclass
class MenuAction:
    """Represents a primary action inside the menu."""

    label: str
    description: str
    handler: Callable[[], None]
    icon_path: str | None = None


class MainMenuWindow(QMainWindow):
    """Main window framing the Civilization-inspired hero panel and actions."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CivOne — Proof of Concept")
        self.resize(1200, 1200)
        self.setMinimumSize(960, 540)
        self._icon_dir = Path(__file__).with_name("icons")

        self._actions = [
            MenuAction(
                "New Campaign",
                "Begin in 4000 BC",
                self._handle_new_campaign,
                self._icon_path("new_campaign.svg"),
            ),
            MenuAction(
                "Continue",
                "Autosave",
                self._handle_continue,
                self._icon_path("continue.svg"),
            ),
            MenuAction(
                "Advance",
                "Phase",
                self._handle_manual_advance,
                self._icon_path("advance_phase.svg"),
            ),
            MenuAction(
                "Load",
                "Chronicle",
                self._handle_load,
                self._icon_path("load_chronicle.svg"),
            ),
            MenuAction(
                "Council",
                "Settings",
                self._handle_settings,
                self._icon_path("settings.svg"),
            ),
            MenuAction(
                "Quit",
                "Desktop",
                self.close,
                self._icon_path("exit.svg"),
            ),
        ]

        central = QWidget(objectName="root")
        layout = QHBoxLayout(central)
        layout.setContentsMargins(48, 48, 48, 48)
        layout.setSpacing(36)

        layout.addWidget(self._build_hero_panel(), stretch=5)
        layout.addStretch(2)

        self.setCentralWidget(central)
        self._apply_styles()

        self.spotlight_data = [
            (
                "Ancient Dawn",
                "Harness rivers, irrigate fertile plains, and lay the first bricks of empire.",
            ),
            (
                "Age of Discovery",
                "Launch caravels across procedural oceans and broker bold treaties.",
            ),
            (
                "Industrial Surge",
                "Automate production lines, electrify cities, and grow your population boons.",
            ),
            (
                "Digital Ascension",
                "Guide research labs toward spaceflight victories and diplomatic breakthroughs.",
            ),
        ]
        self._spotlight_index = 0
        self._update_spotlight()

        self._advisor_topics = (
            "engine.phase_report",
            "engine.phase_changed",
            "advisor.city",
            "advisor.units",
            "advisor.economy",
            "advisor.diplomacy",
        )
        self.engine: CivEngine | None = None
        self.engine_timer = QTimer(self)
        self.engine_timer.setInterval(2500)
        self.engine_timer.timeout.connect(self._advance_engine)
        self.spotlight_timer = QTimer(self)
        self.spotlight_timer.setInterval(4500)
        self.spotlight_timer.timeout.connect(self._rotate_spotlight)
        self._reset_engine()
        self._start_engine_loop()
        self.spotlight_timer.start()

    # region UI factories
    def _build_hero_panel(self) -> QWidget:
        container = QWidget(objectName="heroPanel")
        vbox = QVBoxLayout(container)
        vbox.setSpacing(16)

        title = QLabel("Sid Meier's Civilization I", objectName="title")
        title.setWordWrap(True)
        vbox.addWidget(title)

        subtitle = QLabel(
            "A grand strategy odyssey from 4000 BC to the stars."
            "<br/><span style='font-size:14px;'>"
            "Chart humanity's path with bold diplomacy, city planning, and scientific ambition."
            "</span>",
            objectName="subtitle",
        )
        subtitle.setWordWrap(True)
        vbox.addWidget(subtitle)

        self.spotlight_frame = QWidget(objectName="spotlightFrame")
        self.spotlight_label = QLabel(objectName="spotlightLabel")
        self.spotlight_label.setWordWrap(True)
        spotlight_layout = QVBoxLayout(self.spotlight_frame)
        spotlight_layout.setContentsMargins(24, 18, 24, 18)
        spotlight_layout.setSpacing(8)
        headline = QLabel("Era Spotlight", objectName="spotlightTitle")
        headline.setWordWrap(True)
        spotlight_layout.addWidget(headline)
        spotlight_layout.addWidget(self.spotlight_label)
        vbox.addWidget(self.spotlight_frame)

        stat_row = QHBoxLayout()
        stat_row.setSpacing(12)
        self.stat_totals = [
            QLabel("7 thriving cities", objectName="statBadge"),
            QLabel("12 veteran units", objectName="statBadge"),
            QLabel("+48 science/turn", objectName="statBadge"),
        ]
        for badge in self.stat_totals:
            badge.setAlignment(Qt.AlignCenter)
            stat_row.addWidget(badge)
        vbox.addLayout(stat_row)

        pillars = QLabel(
            "<ul>"
            "<li>Explore procedurally generated worlds</li>"
            "<li>Guide iconic civilizations & advisors</li>"
            "<li>Race rivals to the stars</li>"
            "</ul>",
            objectName="pillars",
        )
        pillars.setWordWrap(True)
        vbox.addWidget(pillars)
        vbox.addStretch(1)

        turn_phase_row = QHBoxLayout()
        self.turn_label = QLabel("Turn 0", objectName="turnLabel")
        self.phase_label = QLabel("Phase: UPKEEP", objectName="phaseLabel")
        turn_phase_row.addWidget(self.turn_label)
        turn_phase_row.addWidget(self.phase_label)
        turn_phase_row.addStretch(1)
        vbox.addLayout(turn_phase_row)

        self.status_banner = QLabel(
            "Advisors await your command.", objectName="statusBanner"
        )
        self.status_banner.setWordWrap(True)
        vbox.addWidget(self.status_banner)

        vbox.addWidget(self._build_command_strip())

        self.advisor_log = QListWidget(objectName="advisorLog")
        self.advisor_log.setAlternatingRowColors(True)
        self.advisor_log.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.advisor_log.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.advisor_log.setMaximumHeight(200)
        vbox.addWidget(self.advisor_log)

        return container

    def _build_command_strip(self) -> QWidget:
        container = QWidget(objectName="commandStrip")
        layout = QHBoxLayout(container)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 12, 0, 12)

        for action in self._actions:
            button = QPushButton(action.label, objectName="commandButton")
            button.setCursor(Qt.PointingHandCursor)
            button.setCheckable(False)
            button.setFlat(True)
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            button.setMinimumHeight(64)
            button.setToolTip(action.description)
            button.setProperty("commandButton", True)
            if action.icon_path:
                button.setIcon(QIcon(action.icon_path))
                button.setIconSize(QSize(28, 28))
            button.clicked.connect(action.handler)
            button.clicked.connect(lambda checked=False, label=action.label: self._reflect_action(label))
            layout.addWidget(button)

        return container

    # endregion

    # region Handlers
    def _reflect_action(self, label: str) -> None:
        self.status_banner.setText(
            f"<b>{label}</b> acknowledged. High Council preparing briefing..."
        )

    def _handle_new_campaign(self) -> None:
        self._reflect_action("New Campaign")
        self._reset_engine()
        self._start_engine_loop()

    def _handle_continue(self) -> None:
        self._reflect_action("Continue Journey")
        self._start_engine_loop()

    def _handle_load(self) -> None:
        self._reflect_action("Load Chronicle")

    def _handle_settings(self) -> None:
        self._reflect_action("World Council")

    def _handle_manual_advance(self) -> None:
        self._reflect_action("Advance Phase")
        self._advance_engine()

    # endregion

    def _refresh_stat_badges(self) -> None:
        if not hasattr(self, "stat_totals"):
            return
        if self.engine is None or self.engine.state is None:
            texts = [
                "— thriving cities",
                "— veteran units",
                "Awaiting science reports",
            ]
        else:
            state = self.engine.state
            city_count = len(state.cities)
            unit_count = len(state.units)
            tech_count = sum(len(player.known_techs) for player in state.players)
            texts = [
                f"{city_count} thriving {'city' if city_count == 1 else 'cities'}",
                f"{unit_count} {'unit' if unit_count == 1 else 'units'} on standby",
                f"{tech_count} recorded discoveries",
            ]
        for label, text in zip(self.stat_totals, texts):
            label.setText(text)

    def _rotate_spotlight(self) -> None:
        if not self.spotlight_data:
            return
        self._spotlight_index = (self._spotlight_index + 1) % len(self.spotlight_data)
        self._update_spotlight()

    def _update_spotlight(self) -> None:
        if not self.spotlight_data:
            self.spotlight_label.setText("No spotlight data available.")
            return
        headline, body = self.spotlight_data[self._spotlight_index]
        self.spotlight_label.setText(
            f"<b>{headline}</b><br/><span style='font-size:14px;'>{body}</span>"
        )

    def _apply_styles(self) -> None:
        base_font = QFont("Cinzel", 12)
        self.setFont(base_font)
        self.setStyleSheet(
            """
            QWidget#root {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #050914,
                    stop:0.35 #14213d,
                    stop:1 #27425f);
                color: #f0f4ff;
            }

            QWidget#heroPanel {
                background-color: rgba(5, 8, 20, 0.45);
                border-radius: 18px;
                padding: 32px;
            }

            QLabel#title {
                font-size: 36px;
                font-weight: 700;
                letter-spacing: 1px;
            }

            QLabel#subtitle {
                font-size: 18px;
                color: #d2dcff;
            }

            QWidget#spotlightFrame {
                background: rgba(5, 8, 20, 0.55);
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 18px;
            }

            QLabel#spotlightTitle {
                font-size: 16px;
                color: #f7c873;
                text-transform: uppercase;
                letter-spacing: 2px;
            }

            QLabel#spotlightLabel {
                font-size: 16px;
                color: #e7f2ff;
            }

            QLabel#statBadge {
                background: rgba(255, 255, 255, 0.08);
                border-radius: 16px;
                padding: 12px 18px;
                font-size: 14px;
                color: #bde8ff;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }

            QLabel#pillars {
                font-size: 16px;
                color: #d2dcff;
            }

            QLabel#turnLabel,
            QLabel#phaseLabel {
                font-size: 14px;
                color: #aee1ff;
            }

            QLabel#statusBanner {
                background-color: rgba(13, 20, 43, 0.65);
                border-radius: 12px;
                padding: 12px 16px;
                font-size: 14px;
                color: #8cffe7;
            }

            QListWidget#advisorLog {
                background-color: rgba(5, 8, 20, 0.55);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 10px;
                padding: 8px;
                color: #d4dcff;
            }

            QListWidget#advisorLog::item {
                padding: 4px 6px;
            }

            QWidget#commandStrip {
                background-color: rgba(255, 255, 255, 0.05);
                border-radius: 16px;
                padding: 4px 8px;
            }

            QPushButton[commandButton="true"] {
                text-align: left;
                padding: 12px 16px;
                border-radius: 14px;
                border: 1px solid rgba(255, 255, 255, 0.12);
                background-color: rgba(7, 14, 30, 0.55);
                color: #fefefe;
                font-size: 14px;
            }

            QPushButton[commandButton="true"]:hover {
                border-color: #f7c873;
                background-color: rgba(247, 200, 115, 0.18);
            }

            QPushButton[commandButton="true"]:pressed {
                background-color: rgba(247, 200, 115, 0.28);
            }
            """
        )

    # endregion

    # region Engine bridge
    def _reset_engine(self) -> None:
        if self.engine is not None:
            self._unbind_engine_events()
        config = GameConfig.default(seed=random.randint(0, 10_000))
        self.engine = CivEngine(config)
        self._bind_engine_events()
        self.status_banner.setText(
            f"New world seeded ({config.seed}). Advisors preparing reports..."
        )
        self._update_turn_phase()
        self.advisor_log.clear()
        self._refresh_stat_badges()

    def _start_engine_loop(self) -> None:
        if not self.engine_timer.isActive():
            self.engine_timer.start()

    def _advance_engine(self) -> None:
        if self.engine is None:
            return
        self.engine.advance_phase()

    def _bind_engine_events(self) -> None:
        if self.engine is None:
            return
        for topic in self._advisor_topics:
            self.engine.event_bus.subscribe(topic, self._handle_engine_event)

    def _unbind_engine_events(self) -> None:
        if self.engine is None:
            return
        for topic in self._advisor_topics:
            self.engine.event_bus.unsubscribe(topic, self._handle_engine_event)

    def _handle_engine_event(self, event: GameEvent) -> None:
        payload = event.payload or {}
        if event.topic == "engine.phase_changed":
            turn = payload.get("turn")
            phase_name = str(payload.get("phase", "")).replace("_", " ").title()
            if turn is not None:
                self.turn_label.setText(f"Turn {turn}")
            if phase_name:
                self.phase_label.setText(f"Phase: {phase_name}")
            self.status_banner.setText(f"Phase advanced: Turn {turn} → {phase_name}")
            self._append_log_entry("Phase", f"Turn {turn} → {phase_name}")
            self._refresh_stat_badges()
            return

        channel = event.topic.split(".")[-1].replace("_", " ").title()
        message = str(payload.get("message") or payload)
        self.status_banner.setText(f"{channel}: {message}")
        self._append_log_entry(channel, message)
        self._refresh_stat_badges()

    def _append_log_entry(self, channel: str, message: str) -> None:
        entry = f"[{channel}] {message}"
        self.advisor_log.insertItem(0, entry)
        if self.advisor_log.count() > 8:
            self.advisor_log.takeItem(self.advisor_log.count() - 1)

    def _update_turn_phase(self) -> None:
        if self.engine is None:
            return
        self.turn_label.setText(f"Turn {self.engine.state.turn_number}")
        self.phase_label.setText(f"Phase: {self.engine.state.phase.name.title()}")

    def _icon_path(self, name: str) -> str:
        return str(self._icon_dir / name)


def main() -> int:
    """Entry point used by both `python -m` and the console script."""
    app = QApplication(sys.argv)
    window = MainMenuWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":  # pragma: no branch
    raise SystemExit(main())
