##
# @file symbols.py
# @brief Single source of truth for all structural terminal glyphs, markers, and block characters.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

# Expander indicators.
EXPANDER_COLLAPSED: str = "+"
EXPANDER_EXPANDED: str = "-"

# Horizontal line glyphs.
LINE_CHAR_UNDER_STRONG: str = "▬"
LINE_CHAR_UNDER_THIN: str = "▁"
LINE_CHAR_SOLID_STRONG: str = "━"
LINE_CHAR_SOLID_THIN: str = "─"
LINE_CHAR_DASHED_STRONG: str = "╍"
LINE_CHAR_DASHED_THIN: str = "╌"
LINE_CHAR_DOTTED_STRONG: str = "┉"
LINE_CHAR_DOTTED_THIN: str = "┄"

# Block, gutter, and diagram glyphs.
BLOCK_LEFT_BAR: str = "▎"
BLOCK_GUTTER_SEP: str = "│"
FLUX_ARROW: str = "➔"

# Vertical and fractional bar glyphs.
BAR_VERT_STRONG: str = "┃"
BAR_VERT_THIN: str = "│"
BAR_HORIZ_BLOCKS: tuple[str, ...] = ("▏", "▎", "▍", "▌", "▋", "▊", "▉", "█")
BAR_VERT_BLOCKS: tuple[str, ...] = ("▁", "▂", "▃", "▄", "▅", "▆", "▇", "█")

# Semantic status markers.
STATUS_GENERIC: str = "▪"
STATUS_HINT: str = "⟡"
STATUS_SUCCESS: str = "✔"
STATUS_ERROR: str = "✖"
STATUS_CRITICAL: str = "▲"
STATUS_WARNING: str = "✱"
STATUS_DEBUG: str = "❖"

# GitHub-Flavored Markdown alert icons.
ALERT_NOTE_ICON: str = "ℹ"  # noqa: RUF001
ALERT_TIP_ICON: str = "✦"
ALERT_IMPORTANT_ICON: str = "⚑"
ALERT_WARNING_ICON: str = "▲"
ALERT_CAUTION_ICON: str = "✖"

# Highlight and miscellaneous glyphs.
HIGHLIGHT_STRONG: str = "▬"
HIGHLIGHT_THIN: str = "▁"
MISC_FLAG: str = "⚑"
MISC_ARROW_RIGHT: str = "🢂"
MISC_TERMINAL: str = "$"
MISC_NONE: str = ""

# Nesting bullets and heading indicators.
ITEM_BULLETS: tuple[str, ...] = ("▪", "▫", "•", "◦", "‣", "▹", "⬥", "⬦")
TITLE_INDICATORS: tuple[str, ...] = ("❱❱❱", "❱❱", "❱", "›››", "››", "›")  # noqa: RUF001


def bullet_for_level(level: int) -> str:
    """Return the bullet glyph for a given nesting level, clamped to level 7."""
    if level < 0:
        return ITEM_BULLETS[0]
    if level >= len(ITEM_BULLETS):
        return ITEM_BULLETS[-1]
    return ITEM_BULLETS[level]


def title_indicator_for_level(level: int) -> str:
    """Return the title indicator glyph for a given level, clamped to level 5."""
    if level < 0 or level >= len(TITLE_INDICATORS):
        return TITLE_INDICATORS[-1]
    return TITLE_INDICATORS[level]
