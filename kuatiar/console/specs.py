##
# @file specs.py
# @brief Semantic status routing specifications and line glyph mappings for ConsoleReporter.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass

from kuatiar.symbols import Symbol


@dataclass(frozen=True)
class StatusSpec:
    """Routing and visual specification for a semantic status level."""

    symbol: str
    token: str
    is_error: bool


LINE_GLYPHS: dict[tuple[str, str], str] = {
    ("under", "strong"): Symbol.LINE_CHAR_UNDER_STRONG,
    ("under", "thin"): Symbol.LINE_CHAR_UNDER_THIN,
    ("dashed", "strong"): Symbol.LINE_CHAR_DASHED_STRONG,
    ("dashed", "thin"): Symbol.LINE_CHAR_DASHED_THIN,
    ("dotted", "strong"): Symbol.LINE_CHAR_DOTTED_STRONG,
    ("dotted", "thin"): Symbol.LINE_CHAR_DOTTED_THIN,
    ("solid", "strong"): Symbol.LINE_CHAR_SOLID_STRONG,
    ("solid", "thin"): Symbol.LINE_CHAR_SOLID_THIN,
}

STATUS_SPECS: dict[str, StatusSpec] = {
    "completed": StatusSpec(Symbol.STATUS_SUCCESS, "success", False),
    "done": StatusSpec(Symbol.STATUS_SUCCESS, "success", False),
    "success": StatusSpec(Symbol.STATUS_SUCCESS, "success", False),
    "succ": StatusSpec(Symbol.STATUS_SUCCESS, "success", False),
    "warning": StatusSpec(Symbol.STATUS_WARNING, "warning", False),
    "warn": StatusSpec(Symbol.STATUS_WARNING, "warning", False),
    "error": StatusSpec(Symbol.STATUS_ERROR, "error", True),
    "critical": StatusSpec(Symbol.STATUS_CRITICAL, "critical", True),
    "crit": StatusSpec(Symbol.STATUS_CRITICAL, "critical", True),
    "debug": StatusSpec(Symbol.STATUS_DEBUG, "debug", False),
    "dbg": StatusSpec(Symbol.STATUS_DEBUG, "debug", False),
    "notice": StatusSpec(Symbol.STATUS_GENERIC, "cyan", False),
    "noti": StatusSpec(Symbol.STATUS_GENERIC, "cyan", False),
    "hint": StatusSpec(Symbol.STATUS_HINT, "info", False),
    "info": StatusSpec(Symbol.STATUS_GENERIC, "info", False),
    "none": StatusSpec(Symbol.MISC_NONE, "info", False),
}

DEFAULT_STATUS_SPEC = StatusSpec(Symbol.STATUS_GENERIC, "gray", False)


def resolve_line_glyph(level: int, line_type: str | None, style: str | None) -> tuple[str, str]:
    """Resolve normalized line type and glyph character for a heading level."""
    default_type = {0: "under", 1: "solid", 2: "dashed"}.get(level, "dotted")
    resolved_type = (line_type or default_type).strip().lower()
    default_style = "strong" if level in (0, 1) else "thin"
    resolved_style = (style or default_style).strip().lower()
    glyph = LINE_GLYPHS.get((resolved_type, resolved_style), Symbol.LINE_CHAR_SOLID_THIN)
    return resolved_type, glyph
