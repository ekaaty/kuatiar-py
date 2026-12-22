##
# @file flux.py
# @brief Horizontal forward workflow Flux widget composing contrasting Pill items.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass

from kuatiar.primitives.symbols import FLUX_ARROW
from kuatiar.widgets.listitem import ListItem, ListMarker, ListMarkerKind
from kuatiar.widgets.pill import Pill
from kuatiar.widgets.rule import Reporter


@dataclass(frozen=True)
class Flux:
    """Labeled horizontal workflow diagram of contrasting Pill stages."""

    steps: list[str]
    label: str = "Flux Diagram:"

    def render(self, r: Reporter) -> None:
        """Emit the Flux diagram to the given Reporter."""
        if not self.steps:
            return
        if r.is_json:
            r.emit_event(
                "flux",
                {
                    "label": self.label,
                    "steps": list(self.steps),
                },
            )
            return

        is_rich = r.is_rich
        pills = [
            Pill(text=step.strip(), bg_token="title_0").format_inline(r.theme, is_rich)
            for step in self.steps
        ]
        arrow = f" {r.color(FLUX_ARROW, 'success')} "

        trimmed = self.label.strip()
        if trimmed:
            ListItem(
                message=trimmed,
                level=1,
                kind=ListMarker(kind=ListMarkerKind.STATUS, status_kind="info"),
            ).render(r)

        leading = "\n" if is_rich else ""
        r.write_stdout(f"{leading}    {arrow.join(pills)}\n")
