##
# @file protocols.py
# @brief Output mode resolution (auto, rich, plain, json) and kuatiar.v1 JSONL streaming.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import json
import os
from typing import Any, TextIO

PROTOCOL_VERSION: str = "kuatiar.v1"


class OutputMode(StrEnum):
    """Supported ConsoleReporter output rendering modes."""

    AUTO = "auto"
    RICH = "rich"
    PLAIN = "plain"
    JSON = "json"


@dataclass(frozen=True)
class ProtocolEnvelope:
    """Structured JSONL record emitted in OutputMode.JSON."""

    event: str
    level: int | None = None
    status: str | None = None
    text: str | None = None
    symbol: str | None = None
    stream: str | None = None
    data: Any = None
    protocol: str = PROTOCOL_VERSION

    def to_json_line(self) -> str:
        """Serialize envelope as a compact single-line JSON object omitting unset fields."""
        payload: dict[str, Any] = {
            "protocol": self.protocol,
            "event": self.event,
        }
        if self.level is not None:
            payload["level"] = self.level
        if self.status is not None:
            payload["status"] = self.status
        if self.text is not None:
            payload["text"] = self.text
        if self.symbol is not None:
            payload["symbol"] = self.symbol
        if self.stream is not None:
            payload["stream"] = self.stream
        if self.data is not None:
            payload["data"] = self.data
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def parse_output_mode(raw: str | OutputMode | None) -> OutputMode:
    """Normalize a string or OutputMode identifier, defaulting to OutputMode.AUTO."""
    if isinstance(raw, OutputMode):
        return raw
    if not raw:
        return OutputMode.AUTO
    normalized = raw.strip().lower()
    for mode in OutputMode:
        if mode.value == normalized:
            return mode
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
