##
# @file table.py
# @brief Multi-column dynamic Table widget and styling configuration.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from kuatiar.primitives.ansi import sanitize_terminal_escapes, strip_ansi, visible_width
from kuatiar.widgets.rule import Reporter, Rule
from kuatiar.widgets.title import Title, TitleOptions


@dataclass(frozen=True)
class TableData:
    """Structured input for rendering an N-column summary table."""

    title: str = ""
    headers: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TableData:
        """Build TableData from a dictionary supporting 'rows' or legacy key-value entries."""
        raw_headers = data.get("headers")
        headers = [str(h) for h in raw_headers] if isinstance(raw_headers, (list, tuple)) else []
        if "rows" in data and isinstance(data["rows"], (list, tuple)):
            rows = [[str(cell) for cell in row] for row in data["rows"]]
        else:
            rows = [
                [str(k), str(v)]
                for k, v in sorted(data.items())
                if k not in ("title", "headers", "rows")
            ]
        return cls(title=str(data.get("title", "")), headers=headers, rows=rows)


@dataclass(frozen=True)
class TableStyleConfig:
    """Borders, header colors, and line styles for tables."""

    title_level: int = 2
    title_color: str = "title_1"
    header_color: str = "title_0"
    header_line: str = "thin"
    border_color: str = "border"
    top_border: str = "strong"
    bottom_border: str = "strong"

    @classmethod
    def from_dict(cls, style_cfg: dict[str, Any]) -> TableStyleConfig:
        """Convert a legacy style dictionary into a TableStyleConfig."""
        title_cfg: dict[str, Any] = style_cfg.get("title", {})
        header_cfg: dict[str, Any] = style_cfg.get("header", {})
        box_cfg: dict[str, Any] = style_cfg.get("box", {})
        border_spec = box_cfg.get("border", ("strong", "none", "strong", "none"))
        if not border_spec or border_spec == "none":
            top, bottom = "none", "none"
        elif isinstance(border_spec, (tuple, list)):
            top = str(border_spec[0]).strip().lower() if len(border_spec) > 0 else "strong"
            bottom = str(border_spec[2]).strip().lower() if len(border_spec) > 2 else "strong"
        else:
            top = bottom = str(border_spec).strip().lower()

        return cls(
            title_level=int(title_cfg.get("level", 2)),
            title_color=str(title_cfg.get("color", "title_1")),
            header_color=str(header_cfg.get("color", "title_0")),
            header_line=str(header_cfg.get("line", "thin")).strip().lower(),
            border_color=str(box_cfg.get("color", "border")),
            top_border=top,
            bottom_border=bottom,
        )


def _compute_widths(data: TableData, term_width: int) -> list[int]:
    cols = max([len(data.headers), *(len(row) for row in data.rows)], default=0)
    if cols == 0:
        return []
    max_w = [4] * cols
    for idx, h in enumerate(data.headers):
        max_w[idx] = max(max_w[idx], visible_width(h))
    for row in data.rows:
        for idx in range(min(cols, len(row))):
            max_w[idx] = max(max_w[idx], visible_width(row[idx]))

    avail = max(term_width - (6 + ((cols - 1) * 3)), cols * 6)
    total = sum(max_w)
    if total <= avail:
        return max_w
    return [max((w * avail) // total, 6) for w in max_w]


def _format_cells(cells: list[str], widths: list[int], paint: Any) -> str:
    last = len(widths) - 1
    out: list[str] = []
    for idx, w in enumerate(widths):
        raw = cells[idx] if idx < len(cells) else ""
        if idx == last:
            out.append(paint(raw))
        else:
            pad = max(w - visible_width(raw), 0)
            out.append(paint(f"{raw}{' ' * pad}   "))
    return "".join(out)


@dataclass(frozen=True)
class Table:
    """Structured N-column summary table preserving row order."""

    data: TableData
    style: TableStyleConfig = field(default_factory=TableStyleConfig)

    def render(self, r: Reporter) -> None:
        """Emit the Table to the given Reporter."""
        if r.is_json:
            r.emit_event(
                "table",
                {
                    "title": self.data.title,
                    "headers": list(self.data.headers),
                    "rows": [list(row) for row in self.data.rows],
                },
            )
            return

        if not self.data.rows and not self.data.headers and not self.data.title:
            return

        if self.data.title:
            lvl = self.style.title_level if self.style.title_level > 0 else 1
            Title(
                text=self.data.title,
                level=-lvl,
                options=TitleOptions(color=self.style.title_color),
            ).render(r)

        widths = _compute_widths(self.data, r.terminal_width(1))
        if not widths:
            return

        rich = r.is_rich
        cfg = self.style

        def emit_rule(stroke: str) -> None:
            if not stroke or stroke == "none":
                return
            if rich:
                Rule(level=1, color=cfg.border_color, line_type="solid", style=stroke).render(r)
            else:
                Rule(level=1, style=stroke).render(r)

        if rich:
            emit_rule(cfg.top_border)
        else:
            r.write_stdout("")

        if any(h.strip() for h in self.data.headers):
            hdr_cells = [
                sanitize_terminal_escapes(h) if rich else strip_ansi(h).upper()
                for h in self.data.headers
            ]
            line = _format_cells(
                hdr_cells,
                widths,
                lambda c: c if (not rich or "\x1b" in c) else r.bold(c, cfg.header_color),
            )
            r.write_stdout(f"    {line}")
            emit_rule(cfg.header_line)

        for row in self.data.rows:

            def paint_body(cell: str) -> str:
                if not rich:
                    return strip_ansi(cell)
                safe = sanitize_terminal_escapes(cell)
                return safe if "\x1b" in safe else r.color(safe, "default")

            r.write_stdout(f"    {_format_cells(row, widths, paint_body)}")

        emit_rule(cfg.bottom_border)
        if rich:
            r.write_stdout("")
