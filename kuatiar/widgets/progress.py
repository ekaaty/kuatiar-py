##
# @file progress.py
# @brief Percentage Progress widget composed atop Bar with side/inside/hidden percentage.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from kuatiar.primitives.ansi import contrast_foreground
from kuatiar.primitives.cell import CellStyle, ThemeReader
from kuatiar.primitives.line import Line, LineSource, LineStyle
from kuatiar.widgets.bar import Bar, BarDirection, BarOptions, BarStyle, clamp_ratio
from kuatiar.widgets.rule import Reporter


class PercentPlacement(StrEnum):
    """Controls where percentage text appears relative to the Progress bar."""

    SIDE = "side"
    INSIDE = "inside"
    HIDDEN = "hidden"


@dataclass(frozen=True)
class ThresholdBand:
    """Maps a minimum percentage threshold (0..100) to a semantic color token."""

    percent: float
    token: str


@dataclass(frozen=True)
class ProgressOptions:
    """Scale, label, percentage placement, embedded layout, and threshold bands."""

    max_value: float = 100.0
    label: str = ""
    percent_placement: PercentPlacement = PercentPlacement.SIDE
    embedded: bool = False
    width: int = 24
    color_token: str = "highlight"
    soft_threshold: float | None = None
    hard_threshold: float | None = None
    thresholds: tuple[ThresholdBand, ...] = ()


def _resolve_token(pct: float, opts: ProgressOptions) -> str:
    if opts.thresholds:
        chosen = opts.color_token
        for band in opts.thresholds:
            if pct >= band.percent:
                chosen = band.token
        return chosen
    if opts.hard_threshold is not None and pct >= opts.hard_threshold:
        return "error"
    if opts.soft_threshold is not None and pct >= opts.soft_threshold:
        return "warning"
    return opts.color_token or "highlight"


def _render_inside_bar(
    theme: ThemeReader | None,
    use_rich: bool,
    width: int,
    ratio: float,
    pct: int,
    active_token: str,
) -> str:
    length = max(width, 6)
    bar_line = Bar(
        BarOptions(
            direction=BarDirection.HORIZONTAL,
            style=BarStyle.FRACTIONAL,
            length=length,
            fill_ratio=ratio,
            fill_glyph="█",
            track_glyph="─",
            color_token=active_token,
            track_token="border",
            level=0,
        )
    ).build_horizontal_line()

    badge = f" {pct}% "
    start = (length - len(badge)) // 2 if length > len(badge) else 0
    filled_cells = min(round(ratio * float(length)), length)

    fill_hex = theme.color(active_token, active_token) if theme is not None else active_token
    fill_fg = contrast_foreground(fill_hex)

    for offset, ch in enumerate(badge):
        pos = start + offset
        if pos >= len(bar_line.cells):
            break
        bar_line.cells[pos].ch = ch
        bar_line.cells[pos].width = 1
        if pos < filled_cells:
            bar_line.cells[pos].style = CellStyle(fg=fill_fg, bg=fill_hex, bold=True)
        else:
            bar_line.cells[pos].style = CellStyle(fg="default", bold=True)

    return Line(LineSource(cells=bar_line.cells), LineStyle()).render(theme, use_rich)


@dataclass(frozen=True)
class Progress:
    """Percentage gauge with optional threshold color bands."""

    value: float
    options: ProgressOptions = field(default_factory=ProgressOptions)

    def render(self, r: Reporter) -> None:
        """Emit the Progress gauge to the given Reporter."""
        opts = self.options
        safe_max = opts.max_value if opts.max_value > 0.0 else 100.0
        ratio = clamp_ratio(self.value / safe_max)
        pct = round(ratio * 100.0)
        active_token = _resolve_token(float(pct), opts)

        if r.is_json:
            r.emit_event(
                "progress",
                {
                    "value": self.value,
                    "max": safe_max,
                    "percent": pct,
                    "label": opts.label.strip() or None,
                    "embedded": opts.embedded,
                    "token": active_token,
                },
            )
            return

        width = max(opts.width, 1)
        if opts.percent_placement == PercentPlacement.INSIDE:
            bar_str = _render_inside_bar(r.theme, r.is_rich, width, ratio, pct, active_token)
        else:
            bar_str = (
                Bar(
                    BarOptions(
                        direction=BarDirection.HORIZONTAL,
                        style=BarStyle.FRACTIONAL,
                        length=width,
                        fill_ratio=ratio,
                        color_token=active_token,
                        track_token="border",
                    )
                )
                .build_horizontal_line()
                .render(r.theme, r.is_rich)
            )

        pct_suffix = f" {pct:3d}%" if opts.percent_placement == PercentPlacement.SIDE else ""
        label_prefix = f"{opts.label.strip()} " if opts.label.strip() else ""
        composed = f"{label_prefix}[{bar_str}]{pct_suffix}"
        r.write_stdout(composed if opts.embedded else f"  {composed}")
