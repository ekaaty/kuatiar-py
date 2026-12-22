##
# @file span.py
# @brief Inline styled text molecule (Span) and decoupled style descriptor (SpanStyle).
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import TYPE_CHECKING

from kuatiar.primitives.ansi import strip_ansi, visible_width
from kuatiar.primitives.cell import Cell, CellStyle, ThemeReader

if TYPE_CHECKING:
    pass


class SpanRole(StrEnum):
    """Semantic inline role of a Span."""

    PLAIN = "plain"
    BOLD = "bold"
    ITALIC = "italic"
    UNDERLINE = "underline"
    STRIKETHROUGH = "strikethrough"
    CODE = "code"
    KBD = "kbd"
    MARK = "mark"
    LINK = "link"
    TOKEN = "token"


@dataclass(frozen=True)
class SpanStyle:
    """Cell styling, semantic role, and horizontal padding of a Span."""

    cell: CellStyle = field(default_factory=CellStyle)
    role: SpanRole = SpanRole.PLAIN
    pad: int = 0
    arg: str = ""

    @classmethod
    def from_role(cls, role: SpanRole, arg: str = "") -> SpanStyle:
        """Construct a SpanStyle for a SpanRole and optional argument (URL or theme token)."""
        if role == SpanRole.BOLD:
            return cls(cell=CellStyle(bold=True), role=role)
        if role == SpanRole.ITALIC:
            return cls(cell=CellStyle(italic=True), role=role)
        if role == SpanRole.UNDERLINE:
            return cls(cell=CellStyle(underline=True), role=role)
        if role == SpanRole.STRIKETHROUGH:
            return cls(cell=CellStyle(strikethrough=True), role=role)
        if role == SpanRole.CODE:
            return cls(cell=CellStyle.from_token("info", contrast_bg=False), role=role, pad=1)
        if role == SpanRole.KBD:
            return cls(cell=CellStyle.from_token("border", contrast_bg=True), role=role, pad=1)
        if role == SpanRole.MARK:
            return cls(cell=CellStyle.from_token("warning", contrast_bg=True), role=role, pad=1)
        if role == SpanRole.LINK:
            return cls(
                cell=CellStyle(fg="link", underline=True, link=arg),
                role=role,
                arg=arg,
            )
        if role == SpanRole.TOKEN:
            return cls(cell=CellStyle.from_token(arg, contrast_bg=False), role=role, arg=arg)
        return cls(role=SpanRole.PLAIN)

    def with_bold(self, bold: bool = True) -> SpanStyle:
        """Return a copy of this SpanStyle with bold toggled."""
        return replace(self, cell=replace(self.cell, bold=bold))


@dataclass
class Span:
    """Inline styled text segment."""

    text: str
    style: SpanStyle

    def __init__(self, text: str, role: SpanRole = SpanRole.PLAIN, arg: str = "") -> None:
        self.text = text
        self.style = SpanStyle.from_role(role, arg)

    def change(self, role: SpanRole, arg: str = "") -> None:
        """Update the SpanRole and optional argument of this Span in place."""
        self.style = SpanStyle.from_role(role, arg)

    def to_cells(self, theme: ThemeReader | None = None) -> list[Cell]:
        """Expand the Span into styled terminal Cells using the active theme."""
        resolved_cell = self.style.cell
        if resolved_cell.bg:
            bg_hex = (
                theme.color(resolved_cell.bg, resolved_cell.bg)
                if theme is not None
                else resolved_cell.bg
            )
            if self.style.role in (SpanRole.KBD, SpanRole.MARK):
                resolved_cell = CellStyle.from_token(bg_hex, contrast_bg=True)
            else:
                resolved_cell = replace(resolved_cell, bg=bg_hex)

        margin = " " * max(self.style.pad, 0)
        display = strip_ansi(f"{margin}{self.text}{margin}")
        return [
            Cell(ch, resolved_cell)
            for ch in display
            if ch not in ("\n", "\r") and ord(ch) >= 0x20 and ord(ch) != 0x7F
        ]

    def render(self, theme: ThemeReader | None = None, use_rich: bool = True) -> str:
        """Render the Span for rich ANSI output or plain-text fallback."""
        if not use_rich:
            if self.style.role == SpanRole.CODE:
                return f"`{self.text}`"
            if self.style.role == SpanRole.KBD:
                return f"[{self.text}]"
            if self.style.role == SpanRole.LINK and self.style.arg and self.style.arg != self.text:
                return f"{self.text} ({self.style.arg})"
            return self.text

        from kuatiar.primitives.line import Line, LineSource, LineStyle

        return Line(LineSource(cells=self.to_cells(theme)), LineStyle()).render(theme, True)

    def visible_width(self, theme: ThemeReader | None = None, use_rich: bool = True) -> int:
        """Return the visible terminal cell width of the rendered Span."""
        return visible_width(self.render(theme, use_rich))
