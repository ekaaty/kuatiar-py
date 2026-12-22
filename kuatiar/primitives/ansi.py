##
# @file ansi.py
# @brief Zero-dependency ANSI/OSC escape parser, WCAG 2.1 sRGB contrast, and safe line wrapping.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

import unicodedata

_ANSI_COLOR_CODES: dict[str, int] = {
    "black": 30,
    "red": 31,
    "green": 32,
    "yellow": 33,
    "blue": 34,
    "magenta": 35,
    "cyan": 36,
    "white": 37,
    "bright_black": 90,
    "bright_red": 91,
    "bright_green": 92,
    "bright_yellow": 93,
    "bright_blue": 94,
    "bright_magenta": 95,
    "bright_cyan": 96,
    "bright_white": 97,
}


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


def parse_hex_rgb(hex_str: str) -> tuple[int, int, int] | None:
    """Parse '#rrggbb', '#rgb', or 'R,G,B' into an (r, g, b) integer tuple."""
    norm = normalize_color_value(hex_str)
    if norm is None:
        return None
    return (int(norm[1:3], 16), int(norm[3:5], 16), int(norm[5:7], 16))


def contrast_foreground(bg_hex: str) -> str:
    """Select '#181a1c' or '#ffffff' based on WCAG 2.1 sRGB relative luminance."""
    rgb = parse_hex_rgb(bg_hex)
    if rgb is None:
        return "#181a1c"

    def linearize(channel: int) -> float:
        s = channel / 255.0
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    lum = 0.2126 * linearize(rgb[0]) + 0.7152 * linearize(rgb[1]) + 0.0722 * linearize(rgb[2])
    return "#181a1c" if lum > 0.179 else "#ffffff"


def sgr_from_style_expr(expr: str, bg_hex: str = "") -> str:
    """Compile a Kuatiar style expression and optional background hex into an ANSI SGR sequence."""
    codes: list[str] = []
    tokens = expr.strip().lower().split()
    expect_bg = False

    for tok in tokens:
        if tok == "on":
            expect_bg = True
            continue
        if expect_bg:
            bg_rgb = parse_hex_rgb(tok)
            if bg_rgb is not None:
                codes.append(f"48;2;{bg_rgb[0]};{bg_rgb[1]};{bg_rgb[2]}")
            elif tok in _ANSI_COLOR_CODES:
                codes.append(str(_ANSI_COLOR_CODES[tok] + 10))
            expect_bg = False
            continue

        if tok == "bold":
            codes.append("1")
        elif tok == "dim":
            codes.append("2")
        elif tok == "italic":
            codes.append("3")
        elif tok == "underline":
            codes.append("4")
        elif tok in ("strikethrough", "strike"):
            codes.append("9")
        elif tok in ("default", "none"):
            pass
        else:
            fg_rgb = parse_hex_rgb(tok)
            if fg_rgb is not None:
                codes.append(f"38;2;{fg_rgb[0]};{fg_rgb[1]};{fg_rgb[2]}")
            elif tok in _ANSI_COLOR_CODES:
                codes.append(str(_ANSI_COLOR_CODES[tok]))

    if bg_hex:
        bg_rgb = parse_hex_rgb(bg_hex)
        if bg_rgb is not None:
            codes.append(f"48;2;{bg_rgb[0]};{bg_rgb[1]};{bg_rgb[2]}")
        elif bg_hex.strip().lower() in _ANSI_COLOR_CODES:
            codes.append(str(_ANSI_COLOR_CODES[bg_hex.strip().lower()] + 10))

    return f"\x1b[{';'.join(codes)}m" if codes else ""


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


def sanitize_terminal_escapes(text: str) -> str:
    """Strip dangerous control sequences (OSC 52, cursor movement) keeping SGR and OSC 8."""
    if "\x1b" not in text:
        return text
    out: list[str] = []
    idx = 0
    n = len(text)
    while idx < n:
        if text[idx] == "\x1b":
            next_idx = _skip_escape_sequence(text, idx + 1)
            seq = text[idx:next_idx]
            if (seq.startswith("\x1b[") and seq.endswith("m")) or seq.startswith("\x1b]8;;"):
                out.append(seq)
            idx = next_idx
            continue
        out.append(text[idx])
        idx += 1
    return "".join(out)


def strip_ansi(text: str) -> str:
    """Remove all CSI and OSC escape sequences from text."""
    if "\x1b" not in text:
        return text
    out: list[str] = []
    idx = 0
    n = len(text)
    while idx < n:
        if text[idx] == "\x1b":
            idx = _skip_escape_sequence(text, idx + 1)
            continue
        out.append(text[idx])
        idx += 1
    return "".join(out)


def char_display_width(ch: str) -> int:
    """Compute visible terminal cell width for a single Unicode scalar."""
    cp = ord(ch)
    if cp < 0x20 or (0x7F <= cp <= 0x9F) or (0x200B <= cp <= 0x200D) or (0xFE00 <= cp <= 0xFE0F):
        return 0
    if unicodedata.east_asian_width(ch) in ("W", "F") or (0x1F300 <= cp <= 0x1F9FF):
        return 2
    return 1


def visible_width(text: str) -> int:
    """Compute visible terminal cell width ignoring CSI and OSC escape sequences."""
    width = 0
    idx = 0
    n = len(text)
    while idx < n:
        if text[idx] == "\x1b":
            idx = _skip_escape_sequence(text, idx + 1)
            continue
        width += char_display_width(text[idx])
        idx += 1
    return width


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
            if seq.startswith("\x1b[") and seq.endswith("m"):
                if seq in ("\x1b[0m", "\x1b[m"):
                    active_sgr.clear()
                else:
                    active_sgr.append(seq)
            current.append(seq)
            idx = next_idx
            continue

        ch = line[idx]
        cw = char_display_width(ch)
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
    if len(text) > 1_048_576:
        text = text[:1_048_576]
    limit = max(max_width, 1)
    out: list[str] = []
    for raw_line in text.split("\n"):
        if not raw_line:
            out.append("")
            continue
        _wrap_single_line(raw_line, limit, out)
    return out or [""]
