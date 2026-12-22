##
# @file alert.py
# @brief GitHub-Flavored Markdown semantic callout Alert composed atop Surface.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from kuatiar.primitives.ansi import wrap_visible
from kuatiar.primitives.line import Line, LineSource, LineStyle
from kuatiar.primitives.span import Span, SpanRole
from kuatiar.primitives.surface import Surface, SurfaceSource, SurfaceStyle
from kuatiar.primitives.symbols import (
    ALERT_CAUTION_ICON,
    ALERT_IMPORTANT_ICON,
    ALERT_NOTE_ICON,
    ALERT_TIP_ICON,
    ALERT_WARNING_ICON,
    BLOCK_LEFT_BAR,
)
from kuatiar.widgets.rule import Reporter


class AlertKind(StrEnum):
    """Semantic category of a GitHub-Flavored Markdown callout alert."""

    NOTE = "note"
    TIP = "tip"
    IMPORTANT = "important"
    WARNING = "warning"
    CAUTION = "caution"

    @classmethod
    def parse(cls, name: str) -> AlertKind:
        """Normalize a string alert type name into an AlertKind."""
        cleaned = name.strip().lower()
        if cleaned == "tip":
            return cls.TIP
        if cleaned == "important":
            return cls.IMPORTANT
        if cleaned in ("warning", "warn"):
            return cls.WARNING
        if cleaned in ("caution", "danger", "error"):
            return cls.CAUTION
        return cls.NOTE

    def label(self) -> str:
        """Return uppercase header label."""
        return self.value.upper()

    def icon(self) -> str:
        """Return semantic Unicode glyph."""
        return {
            AlertKind.TIP: ALERT_TIP_ICON,
            AlertKind.IMPORTANT: ALERT_IMPORTANT_ICON,
            AlertKind.WARNING: ALERT_WARNING_ICON,
            AlertKind.CAUTION: ALERT_CAUTION_ICON,
        }.get(self, ALERT_NOTE_ICON)

    def token(self) -> str:
        """Return semantic theme color token."""
        return {
            AlertKind.TIP: "success",
            AlertKind.IMPORTANT: "debug",
            AlertKind.WARNING: "warning",
            AlertKind.CAUTION: "error",
        }.get(self, "info")


@dataclass(frozen=True)
class Alert:
    """Tinted GFM semantic callout box in block or compact layout."""

    kind: AlertKind = AlertKind.NOTE
    text: str = ""
    compact: bool = False

    def render(self, r: Reporter) -> None:
        """Emit the Alert to the given Reporter."""
        if r.is_json:
            r.emit_event(
                "alert",
                {
                    "kind": self.kind.value,
                    "text": self.text,
                    "compact": self.compact,
                },
            )
            return

        token = self.kind.token()
        fallback_width = r.terminal_width(1)
        style = SurfaceStyle(
            pad_left=2,
            pad_right=2,
            pad_top=1,
            pad_bottom=1,
            bg_token=token,
            tint_alpha=0.16,
            has_tint=True,
            left_bar_char=BLOCK_LEFT_BAR,
            left_bar_token=token,
            line=LineStyle(indent=1),
        )

        header_label = (
            f"{self.kind.icon()} {self.kind.label()}" if r.is_rich else f"[{self.kind.label()}]"
        )
        header_span = Span(header_label, SpanRole.TOKEN, token)
        header_span.style = header_span.style.with_bold()

        inner_w = style.inner_width(fallback_width)
        theme = r.theme
        lines: list[Line] = [Line() for _ in range(style.pad_top)]

        if self.compact:
            prefix = f"{header_span.text} "
            for idx, raw in enumerate(wrap_visible(f"{prefix}{self.text}", inner_w)):
                if idx == 0:
                    body_rest = raw.removeprefix(prefix)
                    spans = [header_span, Span(f" {body_rest}", SpanRole.PLAIN)]
                    lines.append(Line(LineSource(spans=spans, theme=theme), LineStyle()))
                else:
                    lines.append(Line(LineSource(text=raw), LineStyle()))
        else:
            lines.append(Line(LineSource(spans=[header_span], theme=theme), LineStyle()))
            lines.append(Line())
            for raw in wrap_visible(self.text, inner_w):
                lines.append(Line(LineSource(text=raw), LineStyle()))

        lines.extend(Line() for _ in range(style.pad_bottom))

        surf = Surface(SurfaceSource(lines=lines), style)
        for rendered in surf.render(theme, r.is_rich, fallback_width):
            r.write_stdout(rendered)
