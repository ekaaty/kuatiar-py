##
# @file reporter.py
# @brief Core CLI rendering engine delegating to reporter-agnostic widgets and primitives.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import replace
import json
import shutil
import sys
from typing import Any, TextIO

from kuatiar.console.options import ReporterOptions, TitleOptions
from kuatiar.primitives.cell import CellStyle
from kuatiar.primitives.line import Line, LineSource, LineStyle
from kuatiar.protocol import (
    PROTOCOL_SCHEMA_VERSION,
    PROTOCOL_VERSION,
    OutputMode,
    resolve_output_mode,
)
from kuatiar.theme import Theme
from kuatiar.widgets.alert import Alert, AlertKind
from kuatiar.widgets.bar import Bar, BarOptions
from kuatiar.widgets.blockquote import Blockquote
from kuatiar.widgets.codebox import CodeBox, CodeBoxOptions
from kuatiar.widgets.flux import Flux
from kuatiar.widgets.json_dump import JsonDump
from kuatiar.widgets.listitem import ListItem, ListMarker, ListMarkerKind
from kuatiar.widgets.pill import Pill
from kuatiar.widgets.progress import Progress, ProgressOptions
from kuatiar.widgets.rule import Rule, Widget
from kuatiar.widgets.table import Table, TableData, TableStyleConfig
from kuatiar.widgets.textbox import TextBox, TextBoxOptions
from kuatiar.widgets.title import Title


class ConsoleReporter:
    """Semantic CLI rendering engine with ANSI TrueColor, plain fallback, and JSONL mode."""

    def __init__(
        self,
        theme: Theme | None = None,
        stdout: TextIO | None = None,
        stderr: TextIO | None = None,
        use_rich: bool | None = None,
        output_mode: OutputMode | str = OutputMode.AUTO,
        width: int | None = None,
        options: ReporterOptions | None = None,
    ) -> None:
        opts = options or ReporterOptions(
            theme=theme,
            stdout=stdout,
            stderr=stderr,
            use_rich=use_rich,
            output_mode=output_mode,
            width=width,
        )

        self._stdout: TextIO = opts.stdout or sys.stdout
        self._stderr: TextIO = opts.stderr or sys.stderr
        self._fixed_width: int | None = opts.width
        self.theme: Theme = opts.theme if isinstance(opts.theme, Theme) else Theme.default()

        configured = opts.resolved_configured_mode()
        self.mode: OutputMode = resolve_output_mode(configured, self._stdout)
        self.use_rich: bool = self.mode == OutputMode.RICH

    @property
    def is_rich(self) -> bool:
        """Report whether ANSI TrueColor rendering is active."""
        return self.use_rich

    @property
    def is_json(self) -> bool:
        """Report whether JSONL event streaming mode is active."""
        return self.mode == OutputMode.JSON

    @staticmethod
    def tab(level: int = 1) -> str:
        """Generate dynamic indentation spacing based on nesting level."""
        return "  " * max(level, 0)

    @staticmethod
    def message(msg: str, level: int = 0, color: str | None = None) -> str:
        """Format a message with dynamic indentation and optional Rich markup."""
        indent = ConsoleReporter.tab(level)
        if color and color.strip().lower() != "none":
            tag = color.strip().lower()
            return f"{indent}[{tag}]{msg}[/{tag}]"
        return f"{indent}{msg}"

    def _render_styled_text(self, text: str, token: str, bold: bool) -> str:
        base = CellStyle.from_token(token, contrast_bg=False)
        st = replace(base, bold=bold or base.bold)
        return Line(LineSource(text=text, cell_style=st), LineStyle()).render(
            self.theme, self.use_rich
        )

    def color(self, text: str, token: str) -> str:
        """Render text styled with a semantic theme token."""
        return self._render_styled_text(text, token, bold=False)

    def bold(self, text: str, token: str) -> str:
        """Render bold text styled with a semantic theme token."""
        return self._render_styled_text(text, token, bold=True)

    def format_message(self, msg: str, level: int = 0, color: str | None = None) -> str:
        """Format text with indentation and optional semantic theme styling."""
        cleaned = (color or "").strip()
        if not self.use_rich or not cleaned or cleaned.lower() == "none":
            return f"{self.tab(level)}{msg}"
        cell_style = CellStyle.from_token(cleaned, contrast_bg=False)
        lines = msg.split("\n")
        rendered: list[str] = []
        for idx, line in enumerate(lines):
            indent = level if idx == 0 else 0
            rendered.append(
                Line(
                    LineSource(text=line, cell_style=cell_style),
                    LineStyle(indent=indent),
                ).render(self.theme, True)
            )
        return "\n".join(rendered)

    def emit_event(self, event: str, payload: dict[str, Any]) -> None:
        """Serialize a structured kuatiar.v1 JSONL payload to stdout or stderr."""
        record: dict[str, Any] = {
            "version": PROTOCOL_SCHEMA_VERSION,
            "protocol": PROTOCOL_VERSION,
            "event": event,
            **payload,
        }
        line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        if payload.get("stream") == "stderr":
            self.write_stderr(line)
            return
        self.write_stdout(line)

    def write_stdout(self, text: str) -> None:
        """Write a line to the configured standard output stream."""
        print(text, file=self._stdout)

    def write_stderr(self, text: str) -> None:
        """Write a line to the configured standard error stream."""
        print(text, file=self._stderr)

    def terminal_width(self, level: int) -> int:
        """Compute available line width adjusted for indentation level."""
        if self._fixed_width is not None and self._fixed_width > 0:
            columns = self._fixed_width
        else:
            columns = shutil.get_terminal_size(fallback=(80, 24)).columns
        return max(columns - (max(level, 0) * 2 + 4), 10)

    def render(self, widget: Widget) -> None:
        """Render any Widget onto this ConsoleReporter."""
        widget.render(self)

    def line(
        self,
        level: int = 0,
        color: str | None = None,
        line_type: str | None = None,
        style: str | None = None,
    ) -> None:
        """Draw a horizontal separator rule synchronized with terminal width."""
        self.render(Rule(level=level, color=color, line_type=line_type, style=style))

    def title(
        self,
        text: str,
        level: int = 0,
        up_line: str | None = None,
        sub_line: str | bool | None = None,
        color: str | None = None,
        options: TitleOptions | None = None,
    ) -> None:
        """Render an uppercase section header with optional top and bottom rules."""
        opt = options or TitleOptions(up_line=up_line, sub_line=sub_line, color=color)
        self.render(Title(text=text, level=level, options=opt))

    def item(
        self,
        msg: str,
        nested: bool = False,
        level: int = 0,
        symbol: str | None = None,
    ) -> None:
        """Render a progression list item with level-aware bullet glyphs."""
        self.render(
            ListItem(
                message=msg,
                level=level,
                kind=ListMarker(
                    kind=ListMarkerKind.BULLET,
                    nested=nested,
                    custom=symbol or "",
                ),
            )
        )

    def status(self, level_type: str, msg: str, ilevel: int = 1) -> None:
        """Render a semantic status message routed automatically to stdout or stderr."""
        self.render(
            ListItem(
                message=msg,
                level=ilevel,
                kind=ListMarker(kind=ListMarkerKind.STATUS, status_kind=level_type),
            )
        )

    def label(self, text: str, bg_token: str = "info") -> None:
        """Render a contrasting pill label."""
        self.render(Pill(text=text, bg_token=bg_token))

    def badge(self, icon: str, text: str, bg_token: str = "info") -> None:
        """Render an icon-prefixed contrasting badge pill."""
        self.render(Pill(text=text, icon=icon, bg_token=bg_token))

    def flux_diagram(self, steps: list[str], label: str = "Flux Diagram: ") -> None:
        """Render a two-line horizontal workflow pipeline with WCAG contrast badges."""
        self.render(Flux(steps=steps, label=label))

    def textbox(self, content: str, options: TextBoxOptions | None = None) -> None:
        """Render wrapped text inside a padded Surface container."""
        self.render(TextBox(content=content, options=options or TextBoxOptions()))

    def codebox(self, code: str, options: CodeBoxOptions | None = None) -> None:
        """Render a fenced code block with optional language badge and line numbers."""
        self.render(CodeBox(code=code, options=options or CodeBoxOptions()))

    def blockquote(self, text: str, level: int = 1) -> None:
        """Render indented text with a continuous left vertical accent bar."""
        self.render(Blockquote(text=text, level=level))

    def alert(self, kind: AlertKind | str, text: str, compact: bool = False) -> None:
        """Render a GitHub-Flavored Markdown semantic callout box."""
        resolved = kind if isinstance(kind, AlertKind) else AlertKind.parse(kind)
        self.render(Alert(kind=resolved, text=text, compact=compact))

    def bar(self, options: BarOptions | None = None) -> None:
        """Render a horizontal or vertical bar primitive."""
        self.render(Bar(options=options or BarOptions()))

    def progress(self, value: float, options: ProgressOptions | None = None) -> None:
        """Render a percentage gauge with optional threshold bands."""
        self.render(Progress(value=value, options=options or ProgressOptions()))

    def table(
        self,
        data: TableData | dict[str, Any],
        style: TableStyleConfig | dict[str, Any] | None = None,
    ) -> None:
        """Render a structured N-column summary table preserving row order."""
        table_data = data if isinstance(data, TableData) else TableData.from_dict(data)
        if style is None:
            table_style = TableStyleConfig()
        elif isinstance(style, TableStyleConfig):
            table_style = style
        else:
            table_style = TableStyleConfig.from_dict(style)
        self.render(Table(data=table_data, style=table_style))

    def json_dump(self, data_dict: Any) -> None:
        """Render structured data as formatted, syntax-highlighted JSON output."""
        self.render(JsonDump(payload=data_dict))


__all__ = ["ConsoleReporter"]
