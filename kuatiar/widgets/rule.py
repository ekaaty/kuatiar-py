##
# @file rule.py
# @brief Horizontal separator Rule widget and backend-agnostic Reporter/Widget protocols.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from kuatiar.primitives.cell import ThemeReader
from kuatiar.primitives.symbols import (
    LINE_CHAR_DASHED_STRONG,
    LINE_CHAR_DASHED_THIN,
    LINE_CHAR_DOTTED_STRONG,
    LINE_CHAR_DOTTED_THIN,
    LINE_CHAR_SOLID_STRONG,
    LINE_CHAR_SOLID_THIN,
    LINE_CHAR_UNDER_STRONG,
    LINE_CHAR_UNDER_THIN,
)

_LINE_GLYPHS: dict[tuple[str, str], str] = {
    ("under", "strong"): LINE_CHAR_UNDER_STRONG,
    ("under", "thin"): LINE_CHAR_UNDER_THIN,
    ("dashed", "strong"): LINE_CHAR_DASHED_STRONG,
    ("dashed", "thin"): LINE_CHAR_DASHED_THIN,
    ("dotted", "strong"): LINE_CHAR_DOTTED_STRONG,
    ("dotted", "thin"): LINE_CHAR_DOTTED_THIN,
    ("solid", "strong"): LINE_CHAR_SOLID_STRONG,
    ("solid", "thin"): LINE_CHAR_SOLID_THIN,
}


class Reporter(Protocol):
    """Backend-agnostic semantic rendering interface implemented by ConsoleReporter."""

    @property
    def theme(self) -> ThemeReader: ...
    @property
    def is_rich(self) -> bool: ...
    @property
    def is_json(self) -> bool: ...
    def terminal_width(self, level: int) -> int: ...
    def write_stdout(self, text: str) -> None: ...
    def write_stderr(self, text: str) -> None: ...
    def emit_event(self, event: str, payload: dict[str, Any]) -> None: ...
    def color(self, text: str, token: str) -> str: ...
    def bold(self, text: str, token: str) -> str: ...
    def format_message(self, msg: str, level: int = 0, color: str | None = None) -> str: ...


class Widget(Protocol):
    """Protocol implemented by all reporter-agnostic visual components."""

    def render(self, r: Reporter) -> None: ...


def resolve_line_glyph(level: int, line_type: str | None, style: str | None) -> tuple[str, str]:
    """Resolve normalized line type and glyph character for a heading level."""
    default_type = {0: "under", 1: "solid", 2: "dashed"}.get(level, "dotted")
    resolved_type = (line_type or default_type).strip().lower()
    default_style = "strong" if level in (0, 1) else "thin"
    resolved_style = (style or default_style).strip().lower()
    glyph = _LINE_GLYPHS.get((resolved_type, resolved_style), LINE_CHAR_SOLID_THIN)
    return resolved_type, glyph


@dataclass(frozen=True)
class Rule:
    """Horizontal separator rule synchronized with terminal width."""

    level: int = 0
    color: str | None = None
    line_type: str | None = None
    style: str | None = None

    def render(self, r: Reporter) -> None:
        """Emit the Rule to the given Reporter."""
        resolved_type, glyph = resolve_line_glyph(self.level, self.line_type, self.style)
        if r.is_json:
            r.emit_event(
                "line",
                {
                    "level": self.level,
                    "color": self.color,
                    "line_type": resolved_type,
                    "style": self.style,
                },
            )
            return

        if self.level < 0:
            return

        resolved_color = (self.color or "").strip() or f"title_{min(self.level, 5)}"
        rendered_line = f" {glyph * r.terminal_width(self.level)}"
        r.write_stdout(r.format_message(rendered_line, level=self.level, color=resolved_color))
