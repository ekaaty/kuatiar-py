##
# @file cell.py
# @brief Atomic terminal cell (Cell) and cell styling descriptor (CellStyle).
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from kuatiar.primitives.ansi import (
    char_display_width,
    contrast_foreground,
    sgr_from_style_expr,
)


class ThemeReader(Protocol):
    """Minimal theme lookup contract required by primitives and widgets."""

    def get(self, token: str, fallback: str = "default") -> str: ...
    def color(self, token: str, fallback: str = "#fcfcfc") -> str: ...
    def tint_color(self, base_token: str, overlay_token: str, alpha: float) -> str: ...
    def tint_background(self, token: str, alpha: float) -> str: ...


@dataclass(frozen=True)
class CellStyle:
    """Foreground, background, SGR modifiers, and OSC 8 link attributes for a Cell."""

    fg: str = ""
    bg: str = ""
    bold: bool = False
    dim: bool = False
    italic: bool = False
    underline: bool = False
    strikethrough: bool = False
    link: str = ""

    @classmethod
    def from_token(cls, token_or_expr: str, contrast_bg: bool = False) -> CellStyle:
        """Construct a CellStyle from a token or color expression with optional WCAG contrast."""
        trimmed = token_or_expr.strip()
        if not trimmed or trimmed.lower() == "none":
            return cls()
        if contrast_bg:
            return cls(
                fg=contrast_foreground(trimmed),
                bg=trimmed,
                bold=True,
            )
        return cls(fg=trimmed)

    def is_zero(self) -> bool:
        """Report whether the CellStyle carries no styling attributes."""
        return not (
            self.fg
            or self.bg
            or self.bold
            or self.dim
            or self.italic
            or self.underline
            or self.strikethrough
            or self.link
        )

    def to_sgr(self, theme: ThemeReader | None) -> str:
        """Compile this CellStyle into an ANSI TrueColor SGR prefix sequence."""
        parts: list[str] = []
        if self.fg:
            parts.append(theme.get(self.fg, self.fg) if theme is not None else self.fg)
        if self.bold:
            parts.append("bold")
        if self.dim:
            parts.append("dim")
        if self.italic:
            parts.append("italic")
        if self.underline:
            parts.append("underline")
        if self.strikethrough:
            parts.append("strikethrough")

        bg_hex = ""
        if self.bg:
            bg_hex = theme.color(self.bg, self.bg) if theme is not None else self.bg

        return sgr_from_style_expr(" ".join(parts), bg_hex=bg_hex)


@dataclass
class Cell:
    """Single terminal character cell with display width and styling."""

    ch: str
    width: int
    style: CellStyle

    def __init__(self, ch: str, style: CellStyle | None = None) -> None:
        scalar = ch[0] if ch else " "
        if ord(scalar) < 0x20 or 0x7F <= ord(scalar) <= 0x9F:
            scalar = " "
        self.ch = scalar
        self.width = char_display_width(scalar)
        self.style = style or CellStyle()

    def change(self, style: CellStyle) -> None:
        """Update the CellStyle of this Cell in place."""
        self.style = style


def glyph_cells(symbol: str, style: CellStyle | None = None) -> list[Cell]:
    """Convert a multi-character symbol string into styled Cells, filtering control characters."""
    st = style or CellStyle()
    return [Cell(ch, st) for ch in symbol if ord(ch) >= 0x20 and not (0x7F <= ord(ch) <= 0x9F)]
