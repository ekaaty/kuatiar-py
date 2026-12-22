##
# @file json_dump.py
# @brief Syntax-highlighted pretty JSON widget (JsonDump).
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any

from kuatiar.widgets.rule import Reporter

_MAX_JSON_DUMP_BYTES: int = 1 << 20

_JSON_TOKEN_RE = re.compile(
    r'("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)'
)


def _highlight_tokens(r: Reporter, raw_json: str) -> str:
    def repl(match: re.Match[str]) -> str:
        tok = match.group(0)
        if tok.startswith('"'):
            if tok.endswith(":"):
                return f"{r.bold(tok[:-1], 'info')}:"
            return r.color(tok, "success")
        if tok in ("true", "false"):
            return r.color(tok, "title_0")
        if tok == "null":
            return r.color(tok, "gray")
        return r.color(tok, "warning")

    return _JSON_TOKEN_RE.sub(repl, raw_json)


@dataclass(frozen=True)
class JsonDump:
    """Renders structured data as pretty-printed, syntax-highlighted JSON."""

    payload: Any

    def render(self, r: Reporter) -> None:
        """Serialize and emit the JSON payload to the given Reporter."""
        if r.is_json:
            r.emit_event("json", {"data": self.payload})
            return

        serialized = json.dumps(self.payload, ensure_ascii=False, indent=2)
        if len(serialized.encode("utf-8")) > _MAX_JSON_DUMP_BYTES:
            raise ValueError(
                f"JSON payload exceeds maximum dump size of {_MAX_JSON_DUMP_BYTES} bytes."
            )

        content = _highlight_tokens(r, serialized) if r.is_rich else serialized
        for line in content.splitlines():
            r.write_stdout(f"    {line}")
