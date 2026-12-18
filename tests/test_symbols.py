##
# @file test_symbols.py
# @brief Unit tests for Kuatiar structural glyphs and symbol definitions.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from kuatiar.symbols import Symbol


def test_symbol_bullet_levels_exist() -> None:
    """Ensure all bullet levels 0 through 7 are defined as non-empty strings."""
    for level in range(8):
        value = getattr(Symbol, f"ITEM_BULLET_LEVEL_{level}")
        assert isinstance(value, str)
        assert len(value) == 1


def test_symbol_title_levels_exist() -> None:
    """Ensure all title indicator levels 0 through 5 are defined."""
    for level in range(6):
        value = getattr(Symbol, f"TITLE_LEVEL_{level}")
        assert isinstance(value, str)
        assert len(value) >= 1


def test_symbol_status_markers() -> None:
    """Verify semantic status symbols are distinct and non-empty."""
    markers = {
        Symbol.STATUS_SUCCESS,
        Symbol.STATUS_ERROR,
        Symbol.STATUS_CRITICAL,
        Symbol.STATUS_WARNING,
        Symbol.STATUS_DEBUG,
        Symbol.STATUS_HINT,
    }
    assert len(markers) == 6
    assert Symbol.MISC_NONE == ""
