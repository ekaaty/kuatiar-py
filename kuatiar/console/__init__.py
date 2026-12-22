##
# @file __init__.py
# @brief Subpackage exports for Kuatiar console rendering components.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from kuatiar.console.options import ReporterOptions, TitleOptions
from kuatiar.console.reporter import ConsoleReporter
from kuatiar.console.richtext import RichText, SpanKind, TextSpan

__all__ = [
    "ConsoleReporter",
    "ReporterOptions",
    "RichText",
    "SpanKind",
    "TextSpan",
    "TitleOptions",
]
