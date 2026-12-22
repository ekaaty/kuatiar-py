##
# @file style.py
# @brief Color normalization, WCAG luminance contrast, and ANSI/OSC-aware width helpers.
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


def _skip_escape_sequence(text: str, idx: int) -> int:
    """Return index immediately following an ESC sequence starting after ESC at idx."""
    n = len(text)
    if idx >= n:
        return n
    opener = text[idx]
    if opener == "[":
        pos = idx + 1
        while pos < n:
            code = ord(text[pos])
            if 0x40 <= code <= 0x7E:
                return pos + 1
            pos += 1
        return n
    if opener == "]":
        pos = idx + 1
        while pos < n:
            if text[pos] == "\x07":
                return pos + 1
            if text[pos] == "\x1b" and pos + 1 < n and text[pos + 1] == "\\":
                return pos + 2
            pos += 1
        return n
    return idx + 1


def _is_wide_codepoint(cp: int) -> bool:
    """Return True if Unicode codepoint occupies two terminal cells."""
    return (
        (0x1100 <= cp <= 0x115F)
        or (0x2329 <= cp <= 0x232A)
        or (0x2E80 <= cp <= 0x303E)
        or (0x3040 <= cp <= 0x33FF)
        or (0x3400 <= cp <= 0x4DBF)
        or (0x4E00 <= cp <= 0x9FFF)
        or (0xA000 <= cp <= 0xA4CF)
        or (0xAC00 <= cp <= 0xD7A3)
        or (0xF900 <= cp <= 0xFAFF)
        or (0xFE10 <= cp <= 0xFE19)
        or (0xFE30 <= cp <= 0xFE6F)
        or (0xFF00 <= cp <= 0xFF60)
        or (0xFFE0 <= cp <= 0xFFE6)
        or (0x1F300 <= cp <= 0x1F64F)
        or (0x1F900 <= cp <= 0x1F9FF)
        or (0x20000 <= cp <= 0x2FFFD)
        or (0x30000 <= cp <= 0x3FFFD)
    )


def _char_display_width(ch: str) -> int:
    """Compute visible terminal cell width for a single Unicode scalar."""
    cp = ord(ch)
    if cp < 0x20 or cp == 0x7F or (0x200B <= cp <= 0x200D) or (0xFE00 <= cp <= 0xFE0F):
        return 0
    return 2 if _is_wide_codepoint(cp) else 1


def visible_width(text: str) -> int:
    """Compute visible terminal cell width ignoring CSI and OSC escape sequences."""
    width = 0
    idx = 0
    n = len(text)
    while idx < n:
        if text[idx] == "\x1b":
            idx = _skip_escape_sequence(text, idx + 1)
            continue
        width += _char_display_width(text[idx])
        idx += 1
    return width


def _track_sgr_state(seq: str, active_sgr: list[str]) -> None:
    """Update active SGR escape list for style continuity across wrapped lines."""
    if not (seq.startswith("\x1b[") and seq.endswith("m")):
        return
    if seq in ("\x1b[0m", "\x1b[m"):
        active_sgr.clear()
    else:
        active_sgr.append(seq)


def _wrap_single_line(line: str, limit: int, out: list[str]) -> None:
    """Wrap a single newline-free line preserving active SGR sequences."""
    current: list[str] = []
    cur_width = 0
    active_sgr: list[str] = []
    idx = 0
    n = len(line)

    while idx < n:
        if line[idx] == "\x1b":
            next_idx = _skip_escape_sequence(line, idx + 1)
            seq = line[idx:next_idx]
            _track_sgr_state(seq, active_sgr)
            current.append(seq)
            idx = next_idx
            continue

        ch = line[idx]
        cw = _char_display_width(ch)
        if cur_width > 0 and cur_width + cw > limit:
            if active_sgr:
                current.append("\x1b[0m")
            out.append("".join(current))
            current = list(active_sgr)
            cur_width = 0

        current.append(ch)
        cur_width += cw
        idx += 1

    out.append("".join(current))


def wrap_visible(text: str, max_width: int) -> list[str]:
    """Wrap text to max_width visible terminal cells without splitting ANSI/OSC sequences."""
    limit = max(max_width, 1)
    out: list[str] = []
    for raw_line in text.split("\n"):
        if not raw_line:
            out.append("")
            continue
        _wrap_single_line(raw_line, limit, out)
    return out or [""]
