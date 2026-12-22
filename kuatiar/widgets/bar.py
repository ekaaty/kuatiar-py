##
# @file bar.py
# @brief Horizontal and vertical Bar widget composed from glyph runs.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
import math

from kuatiar.primitives.cell import CellStyle, ThemeReader, glyph_cells
from kuatiar.primitives.line import Line, LineSource, LineStyle
from kuatiar.primitives.symbols import (
    BAR_HORIZ_BLOCKS,
    BAR_VERT_BLOCKS,
    BAR_VERT_STRONG,
    BAR_VERT_THIN,
    LINE_CHAR_SOLID_STRONG,
    LINE_CHAR_SOLID_THIN,
)
from kuatiar.widgets.rule import Reporter


class BarDirection(StrEnum):
    """Horizontal or vertical bar orientation."""

    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


class BarStyle(StrEnum):
    """Strong, thin, or sub-character fractional block rendering."""

    STRONG = "strong"
    THIN = "thin"
    FRACTIONAL = "fractional"


@dataclass(frozen=True)
class BarOptions:
    """Direction, stroke style, dimensions, ratio, and colors for a Bar."""

    direction: BarDirection = BarDirection.HORIZONTAL
    style: BarStyle = BarStyle.STRONG
    length: int = 24
    fill_ratio: float = 1.0
    fill_glyph: str = ""
    track_glyph: str = ""
    color_token: str = "highlight"
    track_token: str = "border"
    level: int = 1


def clamp_ratio(v: float) -> float:
    return max(0.0, min(1.0, v))


def _bar_segments(ratio: float, length: int) -> tuple[int, int, bool]:
    exact = ratio * float(length)
    whole = min(math.floor(exact), length)
    rem = exact - float(whole)
    if whole < length and rem > 0.0:
        return whole, min(math.floor(rem * 8.0), 7), True
    return whole, 0, False


@dataclass(frozen=True)
class Bar:
    """Horizontal or vertical progress/capacity bar primitive."""

    options: BarOptions = field(default_factory=BarOptions)

    def build_horizontal_line(self) -> Line:
        """Build the underlying Line primitive for horizontal bars and Progress gauges."""
        opts = self.options
        ratio = clamp_ratio(opts.fill_ratio)
        length = max(opts.length, 1)
        whole, partial, has_partial = _bar_segments(ratio, length)

        full_glyph = opts.fill_glyph
        if not full_glyph:
            if opts.style == BarStyle.THIN:
                full_glyph = LINE_CHAR_SOLID_THIN
            elif opts.style == BarStyle.FRACTIONAL:
                full_glyph = BAR_HORIZ_BLOCKS[7]
            else:
                full_glyph = LINE_CHAR_SOLID_STRONG

        empty_glyph = opts.track_glyph
        if not empty_glyph:
            empty_glyph = " " if opts.style == BarStyle.FRACTIONAL else LINE_CHAR_SOLID_THIN

        fg_style = CellStyle.from_token(opts.color_token or "highlight", contrast_bg=False)
        bg_style = CellStyle.from_token(opts.track_token or "border", contrast_bg=False)

        line = Line(
            LineSource(repeated_glyph=full_glyph, repeat_count=whole, cell_style=fg_style),
            LineStyle(),
        )
        used = whole
        if opts.style == BarStyle.FRACTIONAL and has_partial:
            line.cells.extend(glyph_cells(BAR_HORIZ_BLOCKS[partial], fg_style))
            used += 1

        rem = length - used
        if rem > 0:
            empty = Line(
                LineSource(repeated_glyph=empty_glyph, repeat_count=rem, cell_style=bg_style),
                LineStyle(),
            )
            line.cells.extend(empty.cells)
        return line

    def _render_vertical(self, theme: ThemeReader | None, use_rich: bool) -> str:
        opts = self.options
        ratio = clamp_ratio(opts.fill_ratio)
        length = max(opts.length, 1)
        whole, partial, has_partial = _bar_segments(ratio, length)

        full_glyph = opts.fill_glyph
        if not full_glyph:
            if opts.style == BarStyle.THIN:
                full_glyph = BAR_VERT_THIN
            elif opts.style == BarStyle.FRACTIONAL:
                full_glyph = BAR_VERT_BLOCKS[7]
            else:
                full_glyph = BAR_VERT_STRONG

        fg_style = CellStyle.from_token(opts.color_token or "highlight", contrast_bg=False)

        def cell_row(glyph: str) -> str:
            return Line(
                LineSource(repeated_glyph=glyph, repeat_count=1, cell_style=fg_style),
                LineStyle(),
            ).render(theme, use_rich)

        partial_count = 1 if has_partial else 0
        rows: list[str] = [" " for _ in range(length - (whole + partial_count))]
        if has_partial:
            glyph = BAR_VERT_BLOCKS[partial] if opts.style == BarStyle.FRACTIONAL else BAR_VERT_THIN
            rows.append(cell_row(glyph))
        rows.extend(cell_row(full_glyph) for _ in range(whole))
        return "\n".join(rows)

    def render(self, r: Reporter) -> None:
        """Emit the Bar to the given Reporter."""
        if r.is_json:
            r.emit_event(
                "bar",
                {
                    "length": self.options.length,
                    "fill_ratio": clamp_ratio(self.options.fill_ratio),
                    "color": self.options.color_token,
                },
            )
            return

        rendered = (
            self._render_vertical(r.theme, r.is_rich)
            if self.options.direction == BarDirection.VERTICAL
            else self.build_horizontal_line().render(r.theme, r.is_rich)
        )
        indent = "  " * max(self.options.level, 0)
        for line in rendered.split("\n"):
            r.write_stdout(f"{indent}{line}")
