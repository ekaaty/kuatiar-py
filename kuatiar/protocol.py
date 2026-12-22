##
# @file protocol.py
# @brief Output mode resolution (auto, rich, plain, json) and kuatiar.v1 protocol constants.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from enum import StrEnum
import os
from typing import TextIO

PROTOCOL_VERSION: str = "kuatiar.v1"
PROTOCOL_SCHEMA_VERSION: int = 1


class OutputMode(StrEnum):
    """Supported ConsoleReporter output rendering modes."""

    AUTO = "auto"
    RICH = "rich"
    PLAIN = "plain"
    JSON = "json"


def parse_output_mode(raw: str | OutputMode | None) -> OutputMode:
    """Normalize a string or OutputMode identifier, defaulting to OutputMode.AUTO."""
    if isinstance(raw, OutputMode):
        return raw
    if not raw:
        return OutputMode.AUTO
    normalized = raw.strip().lower()
    if normalized in ("rich", "ansi"):
        return OutputMode.RICH
    if normalized in ("plain", "text"):
        return OutputMode.PLAIN
    if normalized in ("json", "jsonl", "gui"):
        return OutputMode.JSON
    return OutputMode.AUTO


def resolve_output_mode(configured: OutputMode, stdout: TextIO) -> OutputMode:
    """Determine effective OutputMode from explicit settings, KUATIAR_OUTPUT, NO_COLOR, and TTY."""
    mode = configured
    if mode == OutputMode.AUTO:
        env_out = os.environ.get("KUATIAR_OUTPUT", "").strip()
        if env_out:
            mode = parse_output_mode(env_out)

    if mode in (OutputMode.JSON, OutputMode.PLAIN):
        return mode

    if "NO_COLOR" in os.environ:
        return OutputMode.PLAIN

    if mode == OutputMode.RICH:
        return OutputMode.RICH

    isatty = getattr(stdout, "isatty", None)
    if callable(isatty) and bool(isatty()):
        return OutputMode.RICH
    return OutputMode.PLAIN
