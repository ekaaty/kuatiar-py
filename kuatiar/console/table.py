##
# @file table.py
# @brief Dynamic N-column table style resolution and rendering helpers for Kuatiar.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from kuatiar.style import visible_width

try:
    from rich.errors import MissingStyle, StyleSyntaxError
    from rich.padding import Padding
    from rich.style import Style
    from rich.table import Table
    from rich.text import Text
except ImportError:
    MissingStyle = ValueError  # type: ignore[misc, assignment]
    StyleSyntaxError = ValueError  # type: ignore[misc, assignment]

if TYPE_CHECKING:
    from kuatiar.console.reporter import ConsoleReporter

_VALID_LINE_STYLES: frozenset[str] = frozenset({"strong", "thin", "dashed", "dotted"})


@dataclass(frozen=True)
class ResolvedTableStyle:
    """Validated visual configuration for Rich table rendering."""

    border_color: str
    header_style: Style | str
    body_style: Style | str
    header_line: str
    top_border: str
    bottom_border: str


def _validate_rich_style(reporter: ConsoleReporter, style_expr: str | None, fallback: str) -> str:
    """Return a valid Rich style string or fall back safely."""
    if not style_expr or reporter.console is None:
        return fallback
    try:
        reporter.console.get_style(style_expr)
    except (MissingStyle, StyleSyntaxError):
        return fallback
    return style_expr


def _resolve_rich_style_obj(
    reporter: ConsoleReporter,
    style_expr: str | None,
    fallback: str,
) -> Style | str:
    """Resolve a theme token or Rich style string into a Rich Style object."""
    if reporter.console is None:
        return fallback
    candidate = style_expr or fallback
    try:
        return reporter.console.get_style(candidate)
    except (MissingStyle, StyleSyntaxError):
        return reporter.console.get_style(fallback)


def _extract_horizontal_borders(border_spec: Any) -> tuple[str, str]:
    """Extract top and bottom border line styles from a box border specification."""
    if not border_spec or border_spec == "none":
        return ("none", "none")

    if isinstance(border_spec, (tuple, list)):
        raw_top = str(border_spec[0]).strip().lower() if len(border_spec) > 0 else "strong"
        raw_bottom = str(border_spec[2]).strip().lower() if len(border_spec) > 2 else "strong"
    else:
        raw_top = raw_bottom = str(border_spec).strip().lower()

    top = raw_top if raw_top in _VALID_LINE_STYLES or raw_top == "none" else "strong"
    bottom = raw_bottom if raw_bottom in _VALID_LINE_STYLES or raw_bottom == "none" else "strong"
    return (top, bottom)


def _normalize_table_rows(data: dict[str, Any]) -> tuple[list[str], list[list[str]]]:
    """Extract headers and rows supporting both N-column 'rows' and legacy key-value dicts."""
    raw_headers = data.get("headers")
    headers: list[str] = (
        [str(h) for h in raw_headers] if isinstance(raw_headers, (list, tuple)) else []
    )

    if "rows" in data and isinstance(data["rows"], (list, tuple)):
        rows = [[str(cell) for cell in row] for row in data["rows"]]
    else:
        rows = [
            [str(key), str(val)]
            for key, val in sorted(data.items())
            if key not in ("title", "headers", "rows")
        ]

    return headers, rows


def _compute_column_widths(
    reporter: ConsoleReporter,
    headers: list[str],
    rows: list[list[str]],
) -> list[int]:
    """Compute balanced column widths fitting inside terminal_width(1)."""
    num_cols = max([len(headers), *(len(row) for row in rows)], default=0)
    if num_cols == 0:
        return []

    widths = [0] * num_cols
    for idx, head in enumerate(headers):
        widths[idx] = max(widths[idx], visible_width(head))
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], visible_width(cell))

    col_padding = 4
    total_width = reporter.terminal_width(1)
    usable_width = max(total_width - ((num_cols - 1) * col_padding), num_cols * 4)

    widths = [max(w, 4) for w in widths]
    sum_natural = sum(widths)
    if sum_natural <= usable_width:
        return widths

    allocated = 0
    for idx in range(num_cols):
        if idx == num_cols - 1:
            widths[idx] = max(usable_width - allocated, 4)
        else:
            scaled = max((widths[idx] * usable_width) // sum_natural, 4)
            widths[idx] = scaled
            allocated += scaled
    return widths


def resolve_table_style(reporter: ConsoleReporter, style_cfg: dict[str, Any]) -> ResolvedTableStyle:
    """Normalize and validate table styling options."""
    header_cfg: dict[str, Any] = style_cfg.get("header", {})
    box_cfg: dict[str, Any] = style_cfg.get("box", {})

    border_color = _validate_rich_style(reporter, box_cfg.get("color"), "border")

    header_style: Style | str = _resolve_rich_style_obj(
        reporter, header_cfg.get("color"), "title_1"
    )
    if isinstance(header_style, Style):
        header_style = header_style + Style(bold=True)
        header_bg = header_cfg.get("background")
        if header_bg:
            valid_bg = _validate_rich_style(reporter, f"on {header_bg}", "")
            if valid_bg and reporter.console is not None:
                header_style = header_style + reporter.console.get_style(valid_bg)

    body_style: Style | str = _resolve_rich_style_obj(reporter, box_cfg.get("color"), "border")
    if isinstance(body_style, Style):
        body_bg = box_cfg.get("background")
        if body_bg:
            valid_bg = _validate_rich_style(reporter, f"on {body_bg}", "")
            if valid_bg and reporter.console is not None:
                body_style = body_style + reporter.console.get_style(valid_bg)

    raw_header_line = str(header_cfg.get("line", "thin")).strip().lower()
    header_line = (
        raw_header_line
        if raw_header_line in _VALID_LINE_STYLES or raw_header_line == "none"
        else "thin"
    )

    border_spec = box_cfg.get("border", ("strong", "none", "strong", "none"))
    top_border, bottom_border = _extract_horizontal_borders(border_spec)

    return ResolvedTableStyle(
        border_color=border_color,
        header_style=header_style,
        body_style=body_style,
        header_line=header_line,
        top_border=top_border,
        bottom_border=bottom_border,
    )


def _to_rich_renderable(cell: str) -> str | Text:
    """Convert cells containing ANSI/OSC escape codes into Rich Text objects."""
    if "\x1b" in cell:
        return Text.from_ansi(cell)
    return cell


def render_rich_table(
    reporter: ConsoleReporter,
    data: dict[str, Any],
    resolved: ResolvedTableStyle,
) -> None:
    """Render an N-column summary table using Rich."""
    assert reporter.console is not None
    headers, rows = _normalize_table_rows(data)
    col_widths = _compute_column_widths(reporter, headers, rows)
    if not col_widths:
        return

    if resolved.top_border != "none":
        reporter.line(
            level=1, color=resolved.border_color, line_type="solid", style=resolved.top_border
        )

    width = reporter.terminal_width(level=1)
    padding_tuple = (0, 3, 0, 0)
    num_cols = len(col_widths)

    if any(h.strip() for h in headers):
        header_table = Table(
            show_header=True,
            header_style=resolved.header_style,
            style=resolved.body_style,
            width=width,
            box=None,
            show_edge=False,
            show_lines=False,
            pad_edge=False,
            padding=padding_tuple,
        )
        for idx in range(num_cols):
            label = headers[idx] if idx < len(headers) else ""
            header_table.add_column(
                _to_rich_renderable(label),
                width=col_widths[idx],
                no_wrap=(idx < num_cols - 1),
            )
        reporter.console.print(Padding(header_table, (0, 0, 0, 4)))

        if resolved.header_line != "none":
            reporter.line(
                level=1,
                color=resolved.border_color,
                line_type="solid",
                style=resolved.header_line,
            )

    body_table = Table(
        show_header=False,
        style=resolved.body_style,
        width=width,
        box=None,
        show_edge=False,
        show_lines=False,
        pad_edge=False,
        padding=padding_tuple,
    )
    for idx in range(num_cols):
        body_table.add_column(width=col_widths[idx], no_wrap=(idx < num_cols - 1))

    for row in rows:
        padded_row = [
            _to_rich_renderable(row[idx]) if idx < len(row) else "" for idx in range(num_cols)
        ]
        body_table.add_row(*padded_row)

    reporter.console.print(Padding(body_table, (0, 0, 0, 4)))

    if resolved.bottom_border != "none":
        reporter.line(
            level=1,
            color=resolved.border_color,
            line_type="solid",
            style=resolved.bottom_border,
        )
    reporter.write_stdout("")


def render_plain_table(reporter: ConsoleReporter, data: dict[str, Any]) -> None:
    """Render an N-column summary table in plain text fallback mode."""
    headers, rows = _normalize_table_rows(data)
    col_widths = _compute_column_widths(reporter, headers, rows)
    if not col_widths:
        return

    reporter.write_stdout("")
    num_cols = len(col_widths)

    def format_cell(text: str, width: int) -> str:
        vw = visible_width(text)
        if vw > width and "\x1b" not in text:
            return text[:width]
        if vw >= width:
            return text
        return f"{text}{' ' * (width - vw)}"

    if any(h.strip() for h in headers):
        hdr_cells = [
            format_cell(headers[idx].upper() if idx < len(headers) else "", col_widths[idx])
            for idx in range(num_cols)
        ]
        reporter.write_stdout(reporter.message("   ".join(hdr_cells), level=1))
        reporter.line(level=1, style="thin")

    for row in rows:
        row_cells = [
            format_cell(row[idx] if idx < len(row) else "", col_widths[idx])
            for idx in range(num_cols)
        ]
        reporter.write_stdout(reporter.message("   ".join(row_cells), level=1))

    reporter.line(level=1, style="strong")
