##
# @file style.py
# @brief Public delegates for color normalization, WCAG 2.1 contrast, and ANSI width helpers.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from kuatiar.primitives.ansi import (
    contrast_foreground,
    normalize_color_value,
    sanitize_terminal_escapes,
    strip_ansi,
    visible_width,
    wrap_visible,
)

__all__ = [
    "contrast_foreground",
    "normalize_color_value",
    "sanitize_terminal_escapes",
    "strip_ansi",
    "visible_width",
    "wrap_visible",
]
