##
# @file title.py
# @brief Hierarchical section Title widget with automatic indicator and optional horizontal rules.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field

from kuatiar.primitives.symbols import title_indicator_for_level
from kuatiar.widgets.rule import Reporter, Rule


@dataclass(frozen=True)
class TitleOptions:
    """Optional header borders, color overrides, and casing for Title."""

    up_line: str | None = None
    sub_line: str | bool | None = None
    rule_before: str | None = None
    rule_after: str | None = None
    no_rule_after: bool = False
    color: str | None = None
    no_uppercase: bool = False

    def effective_before(self) -> str | None:
        return self.rule_before if self.rule_before is not None else self.up_line

    def effective_after(self) -> str | None:
        if isinstance(self.sub_line, str):
            return self.rule_after if self.rule_after is not None else self.sub_line
        return self.rule_after

    def suppress_after(self) -> bool:
        return self.no_rule_after or (self.sub_line is False)


@dataclass(frozen=True)
class Title:
    """Hierarchical section header with indicator glyphs and optional rules."""

    text: str
    level: int = 0
    options: TitleOptions = field(default_factory=TitleOptions)

    def render(self, r: Reporter) -> None:
        """Emit the Title to the given Reporter."""
        opts = self.options
        uppercase = not opts.no_uppercase

        if r.is_json:
            r.emit_event(
                "title",
                {
                    "text": self.text,
                    "level": self.level,
                    "color": opts.color,
                    "no_rule_after": opts.suppress_after(),
                    "uppercase": uppercase,
                },
            )
            return

        before = opts.effective_before()
        if before is not None:
            Rule(level=self.level, color=opts.color, style=before).render(r)

        indicator = title_indicator_for_level(self.level)
        display_level = 1 if self.level < 0 else self.level
        clamped = min(max(self.level, 0), 5)
        resolved_color = (opts.color or "").strip() or (
            f"title_{clamped}" if 0 <= self.level <= 5 else "default"
        )
        heading = self.text.upper() if uppercase else self.text
        header = r.format_message(
            f"{indicator} {heading}", level=display_level, color=resolved_color
        )
        r.write_stdout(f"\n {header}")

        if not opts.suppress_after():
            Rule(level=self.level, color=opts.color, style=opts.effective_after()).render(r)
