##
# @file options.py
# @brief Configuration dataclasses for ConsoleReporter and section titles.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, TextIO

from kuatiar.protocol import OutputMode, parse_output_mode

if TYPE_CHECKING:
    from rich.console import Console

    from kuatiar.theme import Theme


@dataclass(frozen=True)
class ReporterOptions:
    """Structured configuration options for ConsoleReporter instances."""

    theme: Theme | None = None
    console: Console | None = None
    err_console: Console | None = None
    stdout: TextIO | None = None
    stderr: TextIO | None = None
    use_rich: bool | None = None
    output_mode: OutputMode | str = OutputMode.AUTO
    width: int | None = None

    def resolved_configured_mode(self) -> OutputMode:
        """Resolve explicit output mode combining output_mode and legacy use_rich flag."""
        configured = parse_output_mode(self.output_mode)
        if configured == OutputMode.AUTO and self.use_rich is not None:
            return OutputMode.RICH if self.use_rich else OutputMode.PLAIN
        return configured


@dataclass(frozen=True)
class TitleOptions:
    """Optional header borders and color overrides for ConsoleReporter.title."""

    up_line: str | None = None
    sub_line: str | bool | None = None
    color: str | None = None
