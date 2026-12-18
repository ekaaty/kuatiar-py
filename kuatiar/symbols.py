##
# @file symbols.py
# @brief Isolated structural symbols and glyphs for terminal rendering.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations


class Symbol:
    """Isolated structural symbols and glyphs."""

    # Expanders
    EXPANDER_COLLAPSED: str = "+"
    EXPANDER_EXPANDED: str = "-"

    # Item bullets (levels 0 to 6)
    ITEM_BULLET_LEVEL_0: str = "▪"
    ITEM_BULLET_LEVEL_1: str = "▫"
    ITEM_BULLET_LEVEL_2: str = "•"
    ITEM_BULLET_LEVEL_3: str = "◦"
    ITEM_BULLET_LEVEL_4: str = "‣"
    ITEM_BULLET_LEVEL_5: str = "▹"
    ITEM_BULLET_LEVEL_6: str = "⬥"
    ITEM_BULLET_LEVEL_7: str = "⬦"

    # Line chars
    LINE_CHAR_UNDER_STRONG: str = "▬"
    LINE_CHAR_UNDER_THIN: str = "▁"
    LINE_CHAR_SOLID_STRONG: str = "━"
    LINE_CHAR_SOLID_THIN: str = "─"
    LINE_CHAR_DASHED_STRONG: str = "╍"
    LINE_CHAR_DASHED_THIN: str = "╌"
    LINE_CHAR_DOTTED_STRONG: str = "┉"
    LINE_CHAR_DOTTED_THIN: str = "┄"

    # Status Symbols
    STATUS_GENERIC: str = "▪"
    STATUS_HINT: str = "⟡"
    STATUS_SUCCESS: str = "✔"
    STATUS_ERROR: str = "✖"
    STATUS_CRITICAL: str = "▲"
    STATUS_WARNING: str = "✱"
    STATUS_DEBUG: str = "❖"

    # Title indicators (levels 0 to 5)
    TITLE_LEVEL_0: str = "❱❱❱"
    TITLE_LEVEL_1: str = "❱❱"
    TITLE_LEVEL_2: str = "❱"
    TITLE_LEVEL_3: str = "›››"  # noqa: RUF001
    TITLE_LEVEL_4: str = "››"  # noqa: RUF001
    TITLE_LEVEL_5: str = "›"  # noqa: RUF001

    # Highlighted items
    HIGHLIGHT_STRONG: str = "▬"
    HIGHLIGHT_THIN: str = "▁"

    # Miscellaneous
    MISC_FLAG: str = "⚑"
    MISC_ARROW_RIGHT: str = "🢂"
    MISC_TERMINAL: str = "$"
    TERMINAL: str = "$"
    MISC_NONE: str = ""
