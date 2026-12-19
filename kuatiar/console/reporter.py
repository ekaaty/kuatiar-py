##
# @file reporter.py
# @brief Core CLI rendering engine with Rich markup, plain-text fallback, and JSONL mode.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

import shutil
import sys
from typing import Any, TextIO

from kuatiar.console.options import ReporterOptions, TitleOptions
from kuatiar.console.specs import DEFAULT_STATUS_SPEC, STATUS_SPECS, resolve_line_glyph
from kuatiar.console.table import render_plain_table, render_rich_table, resolve_table_style
from kuatiar.console.widgets import render_flux_diagram, render_json_dump
from kuatiar.protocol import (
    OutputMode,
    ProtocolEnvelope,
    resolve_output_mode,
)
from kuatiar.symbols import Symbol
from kuatiar.theme import Theme

try:
    from rich.console import Console

    RICH_CONSOLE_AVAILABLE: bool = True
except ImportError:
    RICH_CONSOLE_AVAILABLE = False


class ConsoleReporter:
    """Semantic CLI rendering engine with Rich markup, plain fallback, and JSONL mode."""

    def __init__(
        self,
        theme: Theme | None = None,
        console: Console | None = None,
        err_console: Console | None = None,
        stdout: TextIO | None = None,
        stderr: TextIO | None = None,
        use_rich: bool | None = None,
        output_mode: OutputMode | str = OutputMode.AUTO,
        width: int | None = None,
        options: ReporterOptions | None = None,
    ) -> None:
        opts = options or ReporterOptions(
            theme=theme,
            console=console,
            err_console=err_console,
            stdout=stdout,
            stderr=stderr,
            use_rich=use_rich,
            output_mode=output_mode,
            width=width,
        )

        self._stdout: TextIO = opts.stdout or sys.stdout
        self._stderr: TextIO = opts.stderr or sys.stderr
        self._fixed_width: int | None = opts.width
        self.theme: Theme = opts.theme or Theme.default()

        configured = opts.resolved_configured_mode()
        self.mode: OutputMode = resolve_output_mode(configured, self._stdout)
        self.use_rich: bool = self.mode == OutputMode.RICH
        rich_theme = self.theme.to_rich_theme()

        if self.use_rich and RICH_CONSOLE_AVAILABLE and rich_theme is not None:
            self.console: Console | None = opts.console or Console(
                theme=rich_theme, markup=True, file=self._stdout, force_terminal=True
            )
            self.err_console: Console | None = opts.err_console or Console(
                theme=rich_theme,
                markup=True,
                stderr=True,
                file=self._stderr,
                force_terminal=True,
            )
        else:
            self.console = None
            self.err_console = None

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

    def _format(self, msg: str, level: int = 0, color: str | None = None) -> str:
        """Format a message with indentation, applying Rich markup only when use_rich is active."""
        if self.use_rich:
            return self.message(msg, level=level, color=color)
        return f"{self.tab(level)}{msg}"

    def emit_json(self, envelope: ProtocolEnvelope) -> None:
        """Emit a single kuatiar.v1 JSONL record to the target stream."""
        line = envelope.to_json_line()
        if envelope.stream == "stderr":
            print(line, file=self._stderr)
            return
        print(line, file=self._stdout)

    def write_stdout(self, text: str) -> None:
        """Write formatted output to the active standard output target."""
        if self.console is not None:
            self.console.print(text)
            return
        print(text, file=self._stdout)

    def write_stderr(self, text: str) -> None:
        """Write formatted output to the active error output target."""
        if self.err_console is not None:
            self.err_console.print(text)
            return
        print(text, file=self._stderr)

    def terminal_width(self, level: int) -> int:
        """Compute available line width adjusted for indentation level."""
        if self._fixed_width is not None and self._fixed_width > 0:
            columns = self._fixed_width
        else:
            columns = shutil.get_terminal_size(fallback=(80, 24)).columns
        return max(columns - (max(level, 0) * 2 + 4), 10)

    def line(
        self,
        level: int = 0,
        color: str | None = None,
        line_type: str | None = None,
        style: str | None = None,
    ) -> None:
        """Draw a horizontal separator line synchronized with terminal width."""
        if level < 0:
            return

        resolved_type, glyph = resolve_line_glyph(level, line_type, style)

        if self.mode == OutputMode.JSON:
            self.emit_json(
                ProtocolEnvelope(
                    event="line",
                    level=level,
                    status=resolved_type,
                    stream="stdout",
                )
            )
            return

        resolved_color = color or f"title_{min(level, 5)}"
        rendered_line = f" {glyph * self.terminal_width(level)}"
        self.write_stdout(self._format(rendered_line, level=level, color=resolved_color))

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

        if self.mode == OutputMode.JSON:
            self.emit_json(
                ProtocolEnvelope(
                    event="title",
                    level=level,
                    text=text,
                    stream="stdout",
                )
            )
            return

        clamped = min(max(level, 0), 5)
        indicator = getattr(Symbol, f"TITLE_LEVEL_{clamped}", Symbol.TITLE_LEVEL_5)

        if opt.up_line is not None:
            self.line(style=opt.up_line, level=level, color=opt.color)

        display_level = 1 if level < 0 else level
        resolved_color = opt.color or f"title_{clamped}"
        raw_title = (
            f"[bold]{indicator}[/bold] {text.upper()}"
            if self.use_rich
            else f"{indicator} {text.upper()}"
        )
        header_text = self._format(
            raw_title,
            level=display_level,
            color=resolved_color,
        )
        self.write_stdout(f"\n {header_text}")

        if opt.sub_line is False:
            return

        resolved_sub_line = opt.sub_line if isinstance(opt.sub_line, str) else None
        self.line(style=resolved_sub_line, level=level, color=opt.color)

    def item(
        self,
        msg: str,
        nested: bool = False,
        level: int = 0,
        symbol: str | None = None,
    ) -> None:
        """Render a progression list item with level-aware bullet glyphs."""
        target_level = level + 1 if nested else level
        clamped_bullet = min(max(target_level, 0), 7)
        bullet = symbol or getattr(
            Symbol, f"ITEM_BULLET_LEVEL_{clamped_bullet}", Symbol.ITEM_BULLET_LEVEL_7
        )

        if self.mode == OutputMode.JSON:
            self.emit_json(
                ProtocolEnvelope(
                    event="item",
                    level=target_level,
                    text=msg,
                    symbol=bullet,
                    stream="stdout",
                )
            )
            return

        raw_item = f"[bold]{bullet}[/bold] {msg}" if self.use_rich else f"{bullet} {msg}"
        self.write_stdout(self._format(raw_item, level=target_level, color="gray"))

    def status(self, level_type: str, msg: str, ilevel: int = 1) -> None:
        """Render a semantic status message routed to stdout or stderr."""
        normalized = level_type.strip().lower()
        spec = STATUS_SPECS.get(normalized, DEFAULT_STATUS_SPEC)

        if self.mode == OutputMode.JSON:
            self.emit_json(
                ProtocolEnvelope(
                    event="status",
                    level=ilevel,
                    status=normalized,
                    text=msg,
                    symbol=spec.symbol,
                    stream="stderr" if spec.is_error else "stdout",
                )
            )
            return

        if spec.symbol == Symbol.MISC_NONE:
            formatted = self._format(f" {msg}", level=ilevel, color=spec.token)
        elif self.use_rich:
            formatted = self._format(
                f"[bold]{spec.symbol}[/bold] {msg}", level=ilevel, color=spec.token
            )
        else:
            formatted = self._format(f"{spec.symbol} {msg}", level=ilevel, color=spec.token)

        if spec.is_error:
            self.write_stderr(formatted)
        else:
            self.write_stdout(formatted)

    def table(self, data: dict[str, Any], style: dict[str, Any] | None = None) -> None:
        """Render a structured summary table with optional title, headers, and borders."""
        if not data:
            return

        if self.mode == OutputMode.JSON:
            self.emit_json(
                ProtocolEnvelope(
                    event="table",
                    text=str(data.get("title", "")),
                    stream="stdout",
                    data=data,
                )
            )
            return

        style_cfg = style or {}
        title_cfg: dict[str, Any] = style_cfg.get("title", {})

        if data.get("title"):
            self.title(
                text=str(data["title"]),
                level=-int(title_cfg.get("level", 1)),
                color=title_cfg.get("color", "title_1"),
            )

        if self.console is not None:
            resolved = resolve_table_style(self, style_cfg)
            render_rich_table(self, data, resolved)
        else:
            render_plain_table(self, data)

    def flux_diagram(self, steps: list[str], label: str = "Flux Diagram: ") -> None:
        """Render a two-line horizontal workflow pipeline with WCAG contrast badges."""
        render_flux_diagram(self, steps=steps, label=label)

    def json_dump(self, data_dict: dict[str, Any]) -> None:
        """Render dictionary data as formatted JSON output."""
        render_json_dump(self, data_dict=data_dict)
