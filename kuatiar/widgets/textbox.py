##
# @file textbox.py
# @brief Rectangular padded container widget (TextBox) composed atop the Surface primitive.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field

from kuatiar.primitives.line import LineStyle
from kuatiar.primitives.surface import Surface, SurfaceSource, SurfaceStyle
from kuatiar.widgets.rule import Reporter


@dataclass(frozen=True)
class TextBoxOptions:
    """Padding, width, background tinting, and left accent bar for a TextBox."""

    level: int = 1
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


@dataclass(frozen=True)
class TextBox:
    """Renders wrapped text inside a padded Surface container."""

    content: str
    options: TextBoxOptions = field(default_factory=TextBoxOptions)

    def render(self, r: Reporter) -> None:
        """Emit the TextBox to the given Reporter."""
        opts = self.options
        if r.is_json:
            r.emit_event(
                "textbox",
                {
                    "content": self.content,
                    "level": opts.level,
                    "bg_token": opts.bg_token.strip() or None,
                    "tint_alpha": opts.tint_alpha if opts.has_tint else None,
                },
            )
            return

        fallback_width = r.terminal_width(opts.level)
        style = SurfaceStyle(
            width=opts.width,
            pad_left=opts.pad_left,
            pad_right=opts.pad_right,
            pad_top=opts.pad_top,
            pad_bottom=opts.pad_bottom,
            bg_token=opts.bg_token,
            tint_alpha=opts.tint_alpha,
            has_tint=opts.has_tint,
            left_bar_char=opts.left_bar_char,
            left_bar_token=opts.left_bar_token,
            line=LineStyle(indent=opts.level),
        )
        surf = Surface(
            SurfaceSource(wrapped_text=self.content, max_width=fallback_width),
            style,
        )
        for line in surf.render(r.theme, r.is_rich, fallback_width):
            r.write_stdout(line)
