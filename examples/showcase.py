#!/usr/bin/env python3
##
# @file showcase.py
# @brief Interactive showcase of Kuatiar terminal formatting components.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

import argparse

from kuatiar import ConsoleReporter, OutputMode, Symbol, Theme


def parse_args() -> argparse.Namespace:
    """Parse CLI flags for the Kuatiar showcase."""
    parser = argparse.ArgumentParser(description="Kuatiar terminal rendering showcase.")
    parser.add_argument(
        "--plain",
        action="store_true",
        help="Disable Rich rendering and preview plain-text fallback output.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured kuatiar.v1 JSONL output.",
    )
    return parser.parse_args()


def run_showcase(mode: OutputMode = OutputMode.AUTO) -> None:
    """Execute a complete visual demonstration of Kuatiar capabilities."""
    theme = Theme.default()
    ui = ConsoleReporter(theme=theme, output_mode=mode)

    # 1. Section Titles Hierarchy
    ui.title("Kuatiar Visual Engine Showcase", level=0)
    ui.title("Subsystem Initialization", level=1)
    ui.title("Local Module Context", level=2)

    # 2. Progression Items & Nested Bullets (aligned under level 2 context)
    ui.item(f"Loading semantic colorscheme palette ({theme.name})", level=3)
    ui.item("Resolving terminal dimensions and indentation", nested=True, level=3)
    ui.item("Checking optional Rich backend availability", nested=True, level=4)
    ui.item("Custom glyph item marker", level=3, symbol=Symbol.MISC_FLAG)

    # 3. Semantic Status Messages (aligned under level 1 section)
    ui.title("Semantic Status Engine", level=1)
    ui.status("info", "Connected to local workspace context.", ilevel=2)
    ui.status(
        "hint",
        "Hint: Run with KUATIAR_OUTPUT=json for structured JSONL events.",
        ilevel=2,
    )
    ui.status("notice", "Configuration file loaded from XDG directory.", ilevel=2)
    ui.status("success", "All static type checks and unit tests passed.", ilevel=2)
    ui.status("warning", "Optional dependency cache is older than 7 days.", ilevel=2)
    ui.status("debug", "Active theme tokens loaded.", ilevel=2)
    ui.status("error", "Simulated recoverable I/O warning on stderr.", ilevel=2)
    ui.status("critical", "Simulated fatal boundary alert on stderr.", ilevel=2)

    # 4. Structured N-Column Summary Table
    backend = "Plain-Text Fallback"
    if ui.mode == OutputMode.RICH:
        backend = "Rich Console"
    elif ui.mode == OutputMode.JSON:
        backend = "kuatiar.v1 JSONL Stream"

    payload = {
        "title": "Repository Health Summary",
        "headers": ["Component", "Current Status", "Compliance"],
        "rows": [
            ["Active Theme", theme.name, "KDE .colors / themerc"],
            ["License Audit", "SPDX GPL-3.0-only", "REUSE 3.2"],
            ["Python Standard", "PEP 484 / 621 / 639", "Zero External Parsers"],
            ["Rendering Backend", backend, "kuatiar.v1 Parity"],
        ],
    }
    style = {
        "title": {"level": 2, "color": "title_1"},
        "header": {"color": "title_1", "line": "thin"},
        "box": {"border": ("strong", "none", "strong", "none"), "color": "border"},
    }
    ui.table(data=payload, style=style)

    # 5. Two-Line Horizontal Workflow Pipeline with WCAG Contrast
    ui.flux_diagram(
        steps=["Discover", "Validate", "Build", "Audit", "Publish"],
        label="Release Pipeline:",
    )

    # 6. Structured JSON Output
    ui.title("JSON Payload Inspection", level=1)
    ui.json_dump(
        {
            "library": "kuatiar",
            "version": "0.9.87",
            "theme": theme.name,
            "output_mode": ui.mode.value,
        }
    )


def main() -> None:
    """Entry point for the Kuatiar CLI demo."""
    args = parse_args()
    mode = OutputMode.AUTO
    if args.json:
        mode = OutputMode.JSON
    elif args.plain:
        mode = OutputMode.PLAIN
    run_showcase(mode=mode)


if __name__ == "__main__":
    main()
