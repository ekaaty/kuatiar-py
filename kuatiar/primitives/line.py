##
# @file line.py
# @brief Horizontal Line sequence of terminal Cells and LineStyle layout descriptor.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import StrEnum

from kuatiar.primitives.ansi import strip_ansi
from kuatiar.primitives.cell import Cell, CellStyle, ThemeReader, glyph_cells
from kuatiar.primitives.span import Span


class TextAlign(StrEnum):
    """Horizontal alignment within a fixed-width Line."""

    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"


@dataclass(frozen=True)
class LineStyle:
    """Indentation, horizontal alignment, target width, and base cell styling."""

    indent: int = 0
    align: TextAlign = TextAlign.LEFT
    width: int = 0
    base: CellStyle = field(default_factory=CellStyle)


@dataclass(frozen=True)
class LineSource:
    """Input content used to construct a Line."""

    cells: list[Cell] | None = None
    text: str = ""
    cell_style: CellStyle = field(default_factory=CellStyle)
    spans: list[Span] | None = None
    theme: ThemeReader | None = None
    repeated_glyph: str = ""
    repeat_count: int = 0


def _sanitize_osc8_url(raw: str) -> str:
    """Strip control characters and escape bytes from an OSC 8 URI."""
    return "".join(ch for ch in raw if ord(ch) >= 0x20 and ch not in ("\x1b", "\x07", "\x7f"))


@dataclass
class Line:
    """Horizontal sequence of terminal Cells with layout styling."""

    cells: list[Cell]
    style: LineStyle

    def __init__(
        self,
        source: LineSource | None = None,
        style: LineStyle | None = None,
    ) -> None:
        src = source or LineSource()
        self.style = style or LineStyle()

        if src.cells is not None:
            self.cells = list(src.cells)
        elif src.spans:
            expanded: list[Cell] = []
            for sp in src.spans:
                expanded.extend(sp.to_cells(src.theme))
            self.cells = expanded
        elif src.repeated_glyph and src.repeat_count > 0:
            unit = glyph_cells(src.repeated_glyph, src.cell_style)
            self.cells = [Cell(c.ch, c.style) for _ in range(src.repeat_count) for c in unit]
        elif src.text:
            cleaned = strip_ansi(src.text)
            self.cells = [
                Cell(ch, src.cell_style)
                for ch in cleaned
                if ch not in ("\n", "\r") and ord(ch) >= 0x20 and ord(ch) != 0x7F
            ]
        else:
            self.cells = []

    def change(self, style: LineStyle) -> None:
        """Update the LineStyle of this Line in place."""
        self.style = style

    def visible_width(self) -> int:
        """Return total display column width of all Cells in this Line."""
        return sum(c.width for c in self.cells)

    def render(self, theme: ThemeReader | None = None, use_rich: bool = True) -> str:
        """Serialize the Line into a plain or ANSI-styled string."""
        indent_str = "  " * max(self.style.indent, 0)
        content_w = self.visible_width()
        left_pad = 0
        right_pad = 0

        if self.style.width > content_w:
            rem = self.style.width - content_w
            if self.style.align == TextAlign.RIGHT:
                left_pad = rem
            elif self.style.align == TextAlign.CENTER:
                left_pad = rem // 2
                right_pad = rem - left_pad
            else:
                right_pad = rem

        composed: list[Cell] = [Cell(" ", self.style.base) for _ in range(left_pad)]
        for cell in self.cells:
            merged_style = cell.style
            if not merged_style.bg and self.style.base.bg:
                merged_style = replace(merged_style, bg=self.style.base.bg)
            if not merged_style.fg and self.style.base.fg:
                merged_style = replace(merged_style, fg=self.style.base.fg)
            composed.append(Cell(cell.ch, merged_style))
        composed.extend(Cell(" ", self.style.base) for _ in range(right_pad))

        if not use_rich:
            return indent_str + "".join(c.ch for c in composed)

        out: list[str] = [indent_str]
        idx = 0
        n = len(composed)
        while idx < n:
            cur_style = composed[idx].style
            run_chars: list[str] = []
            while idx < n and composed[idx].style == cur_style:
                run_chars.append(composed[idx].ch)
                idx += 1
            text_run = "".join(run_chars)
            if not cur_style.is_zero():
                sgr = cur_style.to_sgr(theme)
                if sgr:
                    text_run = f"{sgr}{text_run}\x1b[0m"
            if cur_style.link:
                safe_url = _sanitize_osc8_url(cur_style.link)
                out.append(f"\x1b]8;;{safe_url}\x1b\\{text_run}\x1b]8;;\x1b\\")
            else:
                out.append(text_run)

        return "".join(out)
