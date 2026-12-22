##
# @file options.py
# @brief Configuration dataclasses for ConsoleReporter and section titles.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass
from typing import TextIO

from kuatiar.protocol import OutputMode, parse_output_mode
from kuatiar.widgets.title import TitleOptions


@dataclass(frozen=True)
class ReporterOptions:
    """Structured configuration options for ConsoleReporter instances."""

    theme: object | None = None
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


__all__ = ["ReporterOptions", "TitleOptions"]
