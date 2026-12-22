##
# @file codebox.py
# @brief Syntax-labeled fenced code block container (CodeBox) composed atop Surface.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field

from kuatiar.primitives.ansi import visible_width, wrap_visible
from kuatiar.primitives.cell import CellStyle
from kuatiar.primitives.line import Line, LineSource, LineStyle
from kuatiar.primitives.span import Span, SpanRole
from kuatiar.primitives.surface import Surface, SurfaceSource, SurfaceStyle
from kuatiar.primitives.symbols import BLOCK_GUTTER_SEP, BLOCK_LEFT_BAR
from kuatiar.widgets.rule import Reporter


@dataclass(frozen=True)
class CodeBoxOptions:
    """Language badge, line numbers, indentation, and width for a CodeBox."""

    language: str = ""
    line_numbers: bool = False
    level: int = 1
    width: int = 0


@dataclass(frozen=True)
class CodeBox:
    """Fenced code block with optional top-right language label and line gutter."""

    code: str
    options: CodeBoxOptions = field(default_factory=CodeBoxOptions)

    def render(self, r: Reporter) -> None:
        """Emit the CodeBox to the given Reporter."""
        opts = self.options
        if r.is_json:
            r.emit_event(
                "codebox",
                {
                    "code": self.code,
                    "language": opts.language.strip() or None,
                    "line_numbers": opts.line_numbers,
                    "level": opts.level,
                },
            )
            return

        fallback_width = r.terminal_width(opts.level)
        lang = opts.language.strip()
        pad_top = 0 if lang else 1

        style = SurfaceStyle(
            width=opts.width,
            pad_left=2,
            pad_right=0,
            pad_top=pad_top,
            pad_bottom=1,
            bg_token="bg_alt",
            left_bar_char=BLOCK_LEFT_BAR,
            left_bar_token="border",
            line=LineStyle(indent=opts.level),
        )

        inner_w = style.inner_width(fallback_width)
        code_area_w = max(inner_w - 2, 1)
        theme = r.theme

        raw_lines = self.code.rstrip("\n").split("\n")
        num_width = len(str(max(len(raw_lines), 1)))

        lines: list[Line] = [Line() for _ in range(pad_top)]

        if lang:
            tag_text = f" {lang} "
            tag_bg = theme.tint_color("bg_alt", "#000000", 0.15) if theme is not None else "#1e2124"
            tag_style = CellStyle(fg="muted", bg=tag_bg)
            fill_len = max(inner_w - visible_width(tag_text), 0)
            cells = Line(LineSource(text=" " * fill_len), LineStyle()).cells
            cells.extend(Line(LineSource(text=tag_text, cell_style=tag_style), LineStyle()).cells)
            lines.append(Line(LineSource(cells=cells), LineStyle()))

        for idx, code_line in enumerate(raw_lines, start=1):
            if opts.line_numbers:
                gutter_str = f"{idx:>{num_width}} {BLOCK_GUTTER_SEP} "
                gutter_w = len(gutter_str)
                code_w = max(code_area_w - gutter_w, 1)
                blank_gutter = " " * gutter_w
                for wrap_idx, segment in enumerate(wrap_visible(code_line, code_w)):
                    prefix = gutter_str if wrap_idx == 0 else blank_gutter
                    spans = [
                        Span(prefix, SpanRole.TOKEN, "muted"),
                        Span(segment, SpanRole.PLAIN),
                    ]
                    lines.append(Line(LineSource(spans=spans, theme=theme), LineStyle()))
            else:
                for segment in wrap_visible(code_line, code_area_w):
                    lines.append(Line(LineSource(text=segment), LineStyle()))

        lines.extend(Line() for _ in range(style.pad_bottom))

        surf = Surface(SurfaceSource(lines=lines), style)
        for rendered in surf.render(theme, r.is_rich, fallback_width):
            r.write_stdout(rendered)
