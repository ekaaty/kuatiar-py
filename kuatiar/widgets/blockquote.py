##
# @file blockquote.py
# @brief Indented vertical-accent Blockquote widget composed atop TextBox.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass

from kuatiar.primitives.symbols import BLOCK_LEFT_BAR
from kuatiar.widgets.rule import Reporter
from kuatiar.widgets.textbox import TextBox, TextBoxOptions


@dataclass(frozen=True)
class Blockquote:
    """Renders indented text with a continuous left vertical accent bar."""

    text: str
    level: int = 1

    def render(self, r: Reporter) -> None:
        """Emit the Blockquote to the given Reporter."""
        if r.is_json:
            r.emit_event(
                "blockquote",
                {
                    "text": self.text,
                    "level": self.level,
                },
            )
            return

        TextBox(
            content=self.text,
            options=TextBoxOptions(
                level=self.level,
                pad_left=1,
                pad_right=1,
                left_bar_char=BLOCK_LEFT_BAR,
                left_bar_token="border",
            ),
        ).render(r)
