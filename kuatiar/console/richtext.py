##
# @file richtext.py
# @brief Structured inline text spans (RichText / TextSpan) with ANSI, OSC 8, and plain rendering.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING

from kuatiar.style import contrast_foreground, normalize_color_value, visible_width

if TYPE_CHECKING:
    from kuatiar.theme import Theme


class SpanKind(StrEnum):
    """Semantic inline role of a TextSpan."""

    PLAIN = "plain"
    BOLD = "bold"
    ITALIC = "italic"
    UNDERLINE = "underline"
    STRIKETHROUGH = "strikethrough"
    CODE = "code"
    KBD = "kbd"
    MARK = "mark"
    LINK = "link"
    STYLED = "styled"


def _hex_to_rgb_tuple(hex_color: str) -> tuple[int, int, int] | None:
    """Parse '#rrggbb' or '#rgb' into an (r, g, b) integer tuple."""
    norm = normalize_color_value(hex_color)
    if norm is None:
        return None
    return (int(norm[1:3], 16), int(norm[3:5], 16), int(norm[5:7], 16))


def _sgr_from_style_expr(expr: str) -> str:
    """Convert a Kuatiar style expression into an ANSI SGR sequence."""
    codes: list[str] = []
    tokens = expr.strip().lower().split()
    expect_bg = False
    for tok in tokens:
        if tok == "on":
            expect_bg = True
            continue
        if expect_bg:
            rgb = _hex_to_rgb_tuple(tok)
            if rgb is not None:
                codes.append(f"48;2;{rgb[0]};{rgb[1]};{rgb[2]}")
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
        else:
            rgb = _hex_to_rgb_tuple(tok)
            if rgb is not None:
                codes.append(f"38;2;{rgb[0]};{rgb[1]};{rgb[2]}")
    if not codes:
        return ""
    return f"\x1b[{';'.join(codes)}m"


def _sanitize_osc8_url(url: str) -> str:
    """Strip control characters and escape bytes from an OSC 8 target URI."""
    return "".join(ch for ch in url if ord(ch) >= 0x20 and ch not in ("\x1b", "\x07", "\x7f"))


@dataclass(frozen=True)
class TextSpan:
    """Atomic inline styled text segment."""

    text: str
    kind: SpanKind = SpanKind.PLAIN
    url: str | None = None
    style_expr: str | None = None

    @classmethod
    def plain(cls, text: str) -> TextSpan:
        """Create an unstyled text span."""
        return cls(text=text, kind=SpanKind.PLAIN)

    @classmethod
    def bold(cls, text: str) -> TextSpan:
        """Create a bold inline span."""
        return cls(text=text, kind=SpanKind.BOLD)

    @classmethod
    def italic(cls, text: str) -> TextSpan:
        """Create an italic inline span."""
        return cls(text=text, kind=SpanKind.ITALIC)

    @classmethod
    def underline(cls, text: str) -> TextSpan:
        """Create an underlined inline span."""
        return cls(text=text, kind=SpanKind.UNDERLINE)

    @classmethod
    def strikethrough(cls, text: str) -> TextSpan:
        """Create a strikethrough inline span."""
        return cls(text=text, kind=SpanKind.STRIKETHROUGH)

    @classmethod
    def code(cls, text: str) -> TextSpan:
        """Create an inline code span."""
        return cls(text=text, kind=SpanKind.CODE)

    @classmethod
    def kbd(cls, text: str) -> TextSpan:
        """Create a keyboard keycap span."""
        return cls(text=text, kind=SpanKind.KBD)

    @classmethod
    def mark(cls, text: str) -> TextSpan:
        """Create a highlighted mark span."""
        return cls(text=text, kind=SpanKind.MARK)

    @classmethod
    def link(cls, text: str, url: str) -> TextSpan:
        """Create an OSC 8 hyperlink span."""
        return cls(text=text, kind=SpanKind.LINK, url=url)

    @classmethod
    def styled(cls, text: str, style_expr: str) -> TextSpan:
        """Create a span styled with a theme token or style expression."""
        return cls(text=text, kind=SpanKind.STYLED, style_expr=style_expr)

    def render(self, theme: Theme, use_rich: bool) -> str:
        """Render the span into rich ANSI sequences or plain-text fallback."""
        if not use_rich:
            if self.kind == SpanKind.CODE:
                return f"`{self.text}`"
            if self.kind == SpanKind.KBD:
                return f"[{self.text}]"
            if self.kind == SpanKind.LINK and self.url and self.url != self.text:
                return f"{self.text} ({self.url})"
            return self.text

        if self.kind == SpanKind.PLAIN:
            return self.text
        if self.kind == SpanKind.BOLD:
            return f"\x1b[1m{self.text}\x1b[0m"
        if self.kind == SpanKind.ITALIC:
            return f"\x1b[3m{self.text}\x1b[0m"
        if self.kind == SpanKind.UNDERLINE:
            return f"\x1b[4m{self.text}\x1b[0m"
        if self.kind == SpanKind.STRIKETHROUGH:
            return f"\x1b[9m{self.text}\x1b[0m"
        if self.kind == SpanKind.CODE:
            prefix = _sgr_from_style_expr(theme.get("info", "#1d99f3"))
            return f"{prefix} {self.text} \x1b[0m" if prefix else f" {self.text} "
        if self.kind == SpanKind.KBD:
            bg = theme.color("border", "#6c737a")
            fg = contrast_foreground(bg)
            prefix = _sgr_from_style_expr(f"bold {fg} on {bg}")
            return f"{prefix} {self.text} \x1b[0m"
        if self.kind == SpanKind.MARK:
            bg = theme.color("warning", "#f67400")
            fg = contrast_foreground(bg)
            prefix = _sgr_from_style_expr(f"bold {fg} on {bg}")
            return f"{prefix} {self.text} \x1b[0m"
        if self.kind == SpanKind.LINK:
            prefix = _sgr_from_style_expr(f"underline {theme.get('link', 'bold #1d99f3')}")
            styled_text = f"{prefix}{self.text}\x1b[0m" if prefix else self.text
            safe_url = _sanitize_osc8_url(self.url or "")
            return f"\x1b]8;;{safe_url}\x1b\\{styled_text}\x1b]8;;\x1b\\"
        if self.kind == SpanKind.STYLED:
            resolved = theme.get(self.style_expr or "", self.style_expr or "")
            prefix = _sgr_from_style_expr(resolved)
            return f"{prefix}{self.text}\x1b[0m" if prefix else self.text
        return self.text


@dataclass
class RichText:
    """Ordered sequence of semantic inline TextSpan segments."""

    spans: list[TextSpan] = field(default_factory=list)

    def push(self, span: TextSpan) -> RichText:
        """Append a TextSpan and return self for fluent chaining."""
        self.spans.append(span)
        return self

    def plain_text(self) -> str:
        """Return concatenated raw text without markup or ANSI sequences."""
        return "".join(span.text for span in self.spans)

    def render(self, theme: Theme, use_rich: bool) -> str:
        """Render all spans into a single terminal string."""
        return "".join(span.render(theme, use_rich) for span in self.spans)

    def visible_width(self, theme: Theme, use_rich: bool) -> int:
        """Compute visible terminal cell width of the rendered RichText."""
        return visible_width(self.render(theme, use_rich))
