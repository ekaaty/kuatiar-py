##
# @file listitem.py
# @brief Semantic ListItem widget supporting bullets, ordered indices, and status routing.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from kuatiar.primitives.line import Line, LineSource, LineStyle
from kuatiar.primitives.span import Span, SpanRole
from kuatiar.primitives.symbols import (
    MISC_NONE,
    STATUS_CRITICAL,
    STATUS_DEBUG,
    STATUS_ERROR,
    STATUS_GENERIC,
    STATUS_HINT,
    STATUS_SUCCESS,
    STATUS_WARNING,
    bullet_for_level,
)
from kuatiar.widgets.rule import Reporter


class ListMarkerKind(StrEnum):
    """Distinguishes bulleted, ordered, and semantic status list items."""

    BULLET = "bullet"
    ORDERED = "ordered"
    STATUS = "status"


@dataclass(frozen=True)
class ListMarker:
    """Configures the prefix glyph and routing semantics of a ListItem."""

    kind: ListMarkerKind = ListMarkerKind.BULLET
    nested: bool = False
    custom: str = ""
    index: int = 1
    status_kind: str = "info"


@dataclass(frozen=True)
class _StatusSpec:
    symbol: str
    token: str
    is_error: bool


STATUS_SPECS: dict[str, _StatusSpec] = {
    "completed": _StatusSpec(STATUS_SUCCESS, "success", False),
    "done": _StatusSpec(STATUS_SUCCESS, "success", False),
    "success": _StatusSpec(STATUS_SUCCESS, "success", False),
    "succ": _StatusSpec(STATUS_SUCCESS, "success", False),
    "warning": _StatusSpec(STATUS_WARNING, "warning", False),
    "warn": _StatusSpec(STATUS_WARNING, "warning", False),
    "error": _StatusSpec(STATUS_ERROR, "error", True),
    "critical": _StatusSpec(STATUS_CRITICAL, "critical", True),
    "crit": _StatusSpec(STATUS_CRITICAL, "critical", True),
    "debug": _StatusSpec(STATUS_DEBUG, "debug", False),
    "dbg": _StatusSpec(STATUS_DEBUG, "debug", False),
    "notice": _StatusSpec(STATUS_GENERIC, "cyan", False),
    "noti": _StatusSpec(STATUS_GENERIC, "cyan", False),
    "hint": _StatusSpec(STATUS_HINT, "info", False),
    "info": _StatusSpec(STATUS_GENERIC, "info", False),
    "none": _StatusSpec(MISC_NONE, "info", False),
}

DEFAULT_STATUS_SPEC = _StatusSpec(STATUS_GENERIC, "gray", False)


@dataclass
class ListItem:
    """Single indented list entry or semantic status line."""

    message: str
    level: int = 0
    kind: ListMarker = field(default_factory=ListMarker)

    def _resolved(self) -> tuple[int, str, str, bool]:
        if self.kind.kind == ListMarkerKind.ORDERED:
            return (self.level, f"{self.kind.index}.", "gray", False)
        if self.kind.kind == ListMarkerKind.STATUS:
            spec = STATUS_SPECS.get(self.kind.status_kind.strip().lower(), DEFAULT_STATUS_SPEC)
            return (self.level, spec.symbol, spec.token, spec.is_error)
        target_level = self.level + 1 if self.kind.nested else self.level
        marker = self.kind.custom or bullet_for_level(target_level)
        return (target_level, marker, "gray", False)

    def render(self, r: Reporter) -> None:
        """Emit the ListItem to the given Reporter."""
        target_level, marker, token, to_stderr = self._resolved()

        if r.is_json:
            if self.kind.kind == ListMarkerKind.STATUS:
                r.emit_event(
                    "status",
                    {
                        "kind": self.kind.status_kind.strip().lower(),
                        "message": self.message,
                        "level": target_level,
                        "stderr": to_stderr,
                        "stream": "stderr" if to_stderr else "stdout",
                    },
                )
            elif self.kind.kind == ListMarkerKind.ORDERED:
                r.emit_event(
                    "item",
                    {
                        "message": self.message,
                        "level": target_level,
                        "index": self.kind.index,
                        "symbol": marker,
                    },
                )
            else:
                r.emit_event(
                    "item",
                    {
                        "message": self.message,
                        "level": self.level,
                        "nested": self.kind.nested,
                        "symbol": marker,
                    },
                )
            return

        if marker == MISC_NONE:
            formatted = f"{'  ' * max(target_level, 0)} {self.message}"
        else:
            marker_span = Span(marker, SpanRole.TOKEN, token)
            marker_span.style = marker_span.style.with_bold()
            msg_span = Span(f" {self.message}", SpanRole.TOKEN, token)
            formatted = Line(
                LineSource(spans=[marker_span, msg_span], theme=r.theme),
                LineStyle(indent=target_level),
            ).render(r.theme, r.is_rich)

        if to_stderr:
            r.write_stderr(formatted)
        else:
            r.write_stdout(formatted)
