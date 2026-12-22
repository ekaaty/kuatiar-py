##
# @file surface.py
# @brief Two-dimensional Surface container and SurfaceStyle box layout descriptor.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field, replace

from kuatiar.primitives.ansi import visible_width, wrap_visible
from kuatiar.primitives.cell import Cell, CellStyle, ThemeReader, glyph_cells
from kuatiar.primitives.line import Line, LineSource, LineStyle, TextAlign


@dataclass(frozen=True)
class SurfaceStyle:
    """Padding, background tinting, left accent bar, and line indentation of a Surface."""

    width: int = 0
    pad_left: int = 2
    pad_right: int = 2
    pad_top: int = 0
    pad_bottom: int = 0
    bg_token: str = ""
    tint_alpha: float = 0.0
    has_tint: bool = False
    left_bar_char: str = ""
    left_bar_token: str = ""
    line: LineStyle = field(default_factory=lambda: LineStyle(indent=1, align=TextAlign.LEFT))

    def inner_width(self, fallback_width: int) -> int:
        """Calculate available inner content column width inside borders and padding."""
        bar_w = visible_width(self.left_bar_char)
        box_w = self.width if self.width > 0 else fallback_width
        return max(box_w - (bar_w + self.pad_left + self.pad_right), 1)


@dataclass(frozen=True)
class SurfaceSource:
    """Input lines or wrappable text used to construct a Surface."""

    lines: list[Line] | None = None
    wrapped_text: str = ""
    max_width: int = 80


@dataclass
class Surface:
    """Two-dimensional padded rectangular container of Lines."""

    lines: list[Line]
    style: SurfaceStyle

    def __init__(
        self,
        source: SurfaceSource | None = None,
        style: SurfaceStyle | None = None,
    ) -> None:
        src = source or SurfaceSource()
        self.style = style or SurfaceStyle()

        if src.lines is not None:
            self.lines = list(src.lines)
        else:
            inner_w = self.style.inner_width(src.max_width)
            wrapped = wrap_visible(src.wrapped_text, inner_w)
            built: list[Line] = [Line() for _ in range(max(self.style.pad_top, 0))]
            built.extend(Line(LineSource(text=raw), LineStyle()) for raw in wrapped)
            built.extend(Line() for _ in range(max(self.style.pad_bottom, 0)))
            self.lines = built

    def change(self, style: SurfaceStyle) -> None:
        """Update the SurfaceStyle of this Surface in place."""
        self.style = style

    def render(
        self,
        theme: ThemeReader | None = None,
        use_rich: bool = True,
        fallback_width: int = 80,
    ) -> list[str]:
        """Render every Line in the Surface with uniform background fill, padding, and bar."""
        inner_w = self.style.inner_width(fallback_width)
        bar_glyph = self.style.left_bar_char

        bg_hex = ""
        if self.style.bg_token and theme is not None:
            if self.style.has_tint:
                bg_hex = theme.tint_background(self.style.bg_token, self.style.tint_alpha)
            else:
                bg_hex = theme.color(self.style.bg_token, self.style.bg_token)

        body_style = replace(self.style.line.base, bg=bg_hex)
        bar_style = (
            CellStyle(fg=self.style.left_bar_token, bg=bg_hex, bold=True)
            if self.style.left_bar_token
            else body_style
        )

        out: list[str] = []
        for src_line in self.lines:
            cells: list[Cell] = []
            if bar_glyph:
                cells.extend(glyph_cells(bar_glyph, bar_style))
            cells.extend(Cell(" ", body_style) for _ in range(max(self.style.pad_left, 0)))
            for cell in src_line.cells:
                merged = replace(cell.style, bg=cell.style.bg or body_style.bg)
                cells.append(Cell(cell.ch, merged))
            rem = max(inner_w - src_line.visible_width(), 0)
            pad_r = rem + max(self.style.pad_right, 0)
            cells.extend(Cell(" ", body_style) for _ in range(pad_r))

            out.append(
                Line(
                    LineSource(cells=cells),
                    LineStyle(indent=self.style.line.indent, align=TextAlign.LEFT),
                ).render(theme, use_rich)
            )
        return out
