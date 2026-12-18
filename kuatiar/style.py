##
# @file style.py
# @brief Color normalization and WCAG luminance contrast helpers.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations


def normalize_color_value(raw: str) -> str | None:
    """Convert KDE RGB triplets ('R,G,B') or hex strings into '#rrggbb'."""
    cleaned = raw.strip()
    if not cleaned:
        return None

    if cleaned.startswith("#"):
        hex_val = cleaned.lower()
        if len(hex_val) == 4 and all(ch in "0123456789abcdef" for ch in hex_val[1:]):
            r_ch, g_ch, b_ch = hex_val[1], hex_val[2], hex_val[3]
            return f"#{r_ch}{r_ch}{g_ch}{g_ch}{b_ch}{b_ch}"
        if len(hex_val) == 7 and all(ch in "0123456789abcdef" for ch in hex_val[1:]):
            return hex_val
        return None

    parts = cleaned.split(",")
    if len(parts) < 3:
        return None
    try:
        r = int(parts[0].strip())
        g = int(parts[1].strip())
        b = int(parts[2].strip())
    except ValueError:
        return None

    if not (0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255):
        return None
    return f"#{r:02x}{g:02x}{b:02x}"


def contrast_foreground(bg_hex: str) -> str:
    """Select '#000000' or '#ffffff' based on WCAG perceived brightness."""
    norm = normalize_color_value(bg_hex)
    if norm is None:
        return "#000000"
    r = int(norm[1:3], 16)
    g = int(norm[3:5], 16)
    b = int(norm[5:7], 16)
    luminance = (299 * r + 587 * g + 114 * b) // 1000
    return "#000000" if luminance >= 128 else "#ffffff"
