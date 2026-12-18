##
# @file widgets.py
# @brief Specialized visual components (WCAG flux diagrams and JSON dumps) for Kuatiar.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any

from kuatiar.protocols import OutputMode, ProtocolEnvelope
from kuatiar.theme import contrast_foreground

try:
    from rich.padding import Padding
    from rich.text import Text
except ImportError:
    pass

if TYPE_CHECKING:
    from kuatiar.console.reporter import ConsoleReporter

_JSON_TOKEN_RE = re.compile(
    r'("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)'
)


def render_flux_diagram(
    reporter: ConsoleReporter,
    steps: list[str],
    label: str = "Flux Diagram: ",
) -> None:
    """Render a two-line horizontal workflow pipeline with WCAG contrast badges."""
    if not steps:
        return

    cleaned_label = label.strip() or "Flux Diagram:"

    if reporter.mode == OutputMode.JSON:
        reporter.emit_json(
            ProtocolEnvelope(
                event="flux_diagram",
                level=1,
                text=cleaned_label,
                stream="stdout",
                data=list(steps),
            )
        )
        return

    reporter.status("info", cleaned_label, ilevel=1)
    reporter.write_stdout("")

    if reporter.console is not None:
        bg_hex = reporter.theme.color("title_0", "#3daee9")
        fg_hex = contrast_foreground(bg_hex)
        link_style = reporter.theme.get("link", "bold #1d99f3")
        arrow_sep = f" [{link_style}]➔[/{link_style}] "
        track = arrow_sep.join(
            f"[bold {fg_hex} on {bg_hex}]  {str(step).strip()}  [/bold {fg_hex} on {bg_hex}]"
            for step in steps
        )
        reporter.write_stdout(f"{reporter.tab(2)}{track}")
    else:
        plain_track = " ➔ ".join(f"[ {str(step).strip()} ]" for step in steps)
        reporter.write_stdout(f"{reporter.tab(2)}{plain_track}")

    reporter.write_stdout("")


def _highlight_json(serialized: str, reporter: ConsoleReporter) -> Text:
    """Apply active theme semantic tokens to serialized JSON text."""
    text = Text(serialized, style=reporter.theme.get("default", "default"))

    key_style = reporter.theme.get("info", "#1d99f3")
    str_style = reporter.theme.get("green", "#27ae60")
    num_style = reporter.theme.get("cyan", "#3daee9")
    bool_style = f"italic {reporter.theme.get('info', '#1d99f3')}"

    for match in _JSON_TOKEN_RE.finditer(serialized):
        token = match.group(0)
        start, end = match.span()

        if token.startswith('"'):
            if token.endswith(":"):
                colon_idx = serialized.rfind(":", start, end)
                text.stylize(key_style, start, colon_idx)
            else:
                text.stylize(str_style, start, end)
        elif token in ("true", "false", "null"):
            text.stylize(bool_style, start, end)
        else:
            text.stylize(num_style, start, end)

    return text


def render_json_dump(reporter: ConsoleReporter, data_dict: Any) -> None:
    """Render structured data as formatted, theme-aware JSON output."""
    if reporter.mode == OutputMode.JSON:
        reporter.emit_json(
            ProtocolEnvelope(
                event="json_dump",
                level=1,
                stream="stdout",
                data=data_dict,
            )
        )
        return

    serialized = json.dumps(data_dict, ensure_ascii=False, indent=2)
    if reporter.console is not None:
        highlighted = _highlight_json(serialized, reporter)
        reporter.console.print(Padding(highlighted, (1, 0, 1, 3)))
    else:
        indented = "\n".join(f"   {line}" for line in serialized.splitlines())
        reporter.write_stdout(f"\n{indented}\n")
