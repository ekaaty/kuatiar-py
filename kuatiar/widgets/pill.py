##
# @file pill.py
# @brief Contrasting Pill widget (label and icon-prefixed badge) with automatic WCAG contrast.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass

from kuatiar.primitives.cell import CellStyle, ThemeReader
from kuatiar.primitives.line import Line, LineSource, LineStyle
from kuatiar.widgets.rule import Reporter


@dataclass(frozen=True)
class Pill:
    """Padded contrasting label or icon-prefixed badge."""

    text: str
    icon: str = ""
    bg_token: str = "info"

    def format_inline(self, theme: ThemeReader | None, use_rich: bool) -> str:
        """Render the Pill as an inline ANSI or plain-text string without trailing newlines."""
        ic = self.icon.strip()
        combined = f"{ic} {self.text}" if ic else self.text
        if not use_rich:
            return f"[ {combined} ]"
        token = self.bg_token.strip() or "info"
        bg_hex = theme.color(token, token) if theme is not None else token
        return Line(
            LineSource(
                text=f"  {combined}  ",
                cell_style=CellStyle.from_token(bg_hex, contrast_bg=True),
            ),
            LineStyle(),
        ).render(theme, True)

    def render(self, r: Reporter) -> None:
        """Emit the Pill to the given Reporter."""
        if r.is_json:
            ev = "badge" if self.icon.strip() else "label"
            r.emit_event(
                ev,
                {
                    "icon": self.icon.strip() or None,
                    "text": self.text,
                    "token": self.bg_token.strip() or "info",
                },
            )
            return

        r.write_stdout(f"  {self.format_inline(r.theme, r.is_rich)}")
