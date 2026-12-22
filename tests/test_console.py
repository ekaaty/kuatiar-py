##
# @file test_console.py
# @brief Headless unit tests for ConsoleReporter in Rich, plain-text, and kuatiar.v1 JSONL modes.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

import io
import json

import pytest

from kuatiar.console import ConsoleReporter
from kuatiar.protocol import OutputMode
from kuatiar.symbols import Symbol
from kuatiar.theme import Theme


def _build_plain_reporter() -> tuple[ConsoleReporter, io.StringIO, io.StringIO]:
    """Create a headless plain-text ConsoleReporter with captured streams."""
    stdout = io.StringIO()
    stderr = io.StringIO()
    reporter = ConsoleReporter(
        theme=Theme.builtin_default(),
        stdout=stdout,
        stderr=stderr,
        use_rich=False,
        width=72,
    )
    return reporter, stdout, stderr


def _build_rich_reporter() -> tuple[ConsoleReporter, io.StringIO, io.StringIO]:
    """Create a headless Rich ConsoleReporter with captured streams."""
    stdout = io.StringIO()
    stderr = io.StringIO()
    reporter = ConsoleReporter(
        theme=Theme.builtin_default(),
        stdout=stdout,
        stderr=stderr,
        use_rich=True,
        width=72,
    )
    return reporter, stdout, stderr


def test_tab_and_message_formatting() -> None:
    """Verify dynamic indentation and Rich markup wrapping."""
    assert ConsoleReporter.tab(0) == ""
    assert ConsoleReporter.tab(2) == "    "
    assert ConsoleReporter.tab(-3) == ""
    assert ConsoleReporter.message("hello", level=1, color="INFO") == "  [info]hello[/info]"
    assert ConsoleReporter.message("raw", level=1, color="none") == "  raw"


def test_status_stream_routing_and_hint() -> None:
    """Ensure info/hint/success write to stdout and error/critical write to stderr."""
    reporter, stdout, stderr = _build_plain_reporter()

    reporter.status("success", "Operation complete")
    reporter.status("hint", "Helpful tip")
    reporter.status("error", "Disk full")
    reporter.status("critical", "Kernel panic")

    out_text = stdout.getvalue()
    err_text = stderr.getvalue()

    assert Symbol.STATUS_SUCCESS in out_text
    assert "Operation complete" in out_text
    assert f"{Symbol.STATUS_HINT} Helpful tip" in out_text
    assert "Disk full" not in out_text

    assert Symbol.STATUS_ERROR in err_text
    assert "Disk full" in err_text
    assert Symbol.STATUS_CRITICAL in err_text
    assert "Kernel panic" in err_text


def test_jsonl_protocol_and_no_color(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify kuatiar.v1 JSONL envelopes and NO_COLOR automatic downgrade."""
    stdout = io.StringIO()
    stderr = io.StringIO()
    json_ui = ConsoleReporter(
        theme=Theme.builtin_default(),
        stdout=stdout,
        stderr=stderr,
        output_mode=OutputMode.JSON,
    )

    json_ui.status("hint", "structured hint", ilevel=1)
    envelope = json.loads(stdout.getvalue().strip())
    assert envelope == {
        "protocol": "kuatiar.v1",
        "event": "status",
        "level": 1,
        "status": "hint",
        "text": "structured hint",
        "symbol": Symbol.STATUS_HINT,
        "stream": "stdout",
    }

    monkeypatch.setenv("NO_COLOR", "1")
    plain_ui = ConsoleReporter(
        theme=Theme.builtin_default(),
        stdout=stdout,
        stderr=stderr,
        output_mode=OutputMode.RICH,
    )
    assert plain_ui.mode == OutputMode.PLAIN


def test_title_and_sub_line_suppression() -> None:
    """Verify uppercase header rendering and sub_line=False suppression."""
    reporter, stdout, _ = _build_plain_reporter()

    reporter.title("Deployment", level=0, sub_line=False)
    output = stdout.getvalue()

    assert "DEPLOYMENT" in output
    assert Symbol.TITLE_LEVEL_0 in output
    assert Symbol.LINE_CHAR_UNDER_STRONG not in output


def test_item_nested_indentation() -> None:
    """Verify item bullet selection for root and nested levels."""
    reporter, stdout, _ = _build_plain_reporter()

    reporter.item("Parent task", level=0)
    reporter.item("Child task", nested=True, level=0)

    lines = stdout.getvalue().strip().splitlines()
    assert len(lines) == 2
    assert Symbol.ITEM_BULLET_LEVEL_0 in lines[0]
    assert Symbol.ITEM_BULLET_LEVEL_1 in lines[1]
    assert lines[1].startswith("  ")


def test_n_column_table_rendering_plain_and_rich() -> None:
    """Verify N-column summary table output in both plain and Rich modes."""
    payload = {
        "title": "Service Status",
        "headers": ["Component", "State", "Notes"],
        "rows": [
            ["Database", "Online", "Primary"],
            ["Cache", "Warm", "Redis 7"],
        ],
    }

    plain_rep, plain_out, _ = _build_plain_reporter()
    plain_rep.table(payload)
    plain_text = plain_out.getvalue()
    assert "SERVICE STATUS" in plain_text
    assert "COMPONENT" in plain_text
    assert "Database" in plain_text
    assert "Primary" in plain_text

    rich_rep, rich_out, _ = _build_rich_reporter()
    rich_rep.table(
        payload,
        style={
            "header": {"color": "invalid_color_fallback", "line": "thin"},
            "box": {"border": ("strong", "none", "strong", "none"), "color": "border"},
        },
    )
    rich_text = rich_out.getvalue()
    assert "SERVICE STATUS" in rich_text
    assert "Database" in rich_text
    assert "Redis 7" in rich_text


def test_flux_diagram_and_json_dump() -> None:
    """Verify two-line workflow pipeline diagram and JSON dump rendering."""
    reporter, stdout, _ = _build_plain_reporter()

    reporter.flux_diagram(["Build", "Test", "Deploy"], label="CI Pipeline:")
    reporter.json_dump({"status": "ok", "count": 3})

    output = stdout.getvalue()
    assert "▪ CI Pipeline:\n\n    [ Build ] ➔ [ Test ] ➔ [ Deploy ]" in output

    json_start = output.index("{")
    parsed = json.loads(output[json_start:])
    assert parsed == {"status": "ok", "count": 3}


def test_visible_width_ignores_csi_and_osc8() -> None:
    """Verify visible_width ignores CSI and OSC 8 sequences and handles wide glyphs."""
    from kuatiar import TextSpan, visible_width

    esc = "\x1b"
    bel = "\x07"
    uri = "file:///docs"
    osc_st = f"{esc}]8;;{uri}{esc}\\Docs{esc}]8;;{esc}\\"
    osc_bel = f"{esc}]8;;{uri}{bel}Docs{esc}]8;;{bel}"

    assert visible_width("\x1b[1;32mactive\x1b[0m") == 6
    assert visible_width(osc_st) == 4
    assert visible_width(osc_bel) == 4
    assert visible_width("✔ OK") == 4
    assert visible_width("漢字") == 4

    link_rendered = TextSpan.link("Docs", uri).render(Theme.builtin_default(), use_rich=True)
    assert visible_width(link_rendered) == 4


def test_wrap_visible_preserves_ansi() -> None:
    """Verify wrap_visible wraps by visible cells and preserves active SGR escapes."""
    from kuatiar import visible_width, wrap_visible

    styled = "\x1b[1;32mabcdefghij\x1b[0m"
    wrapped = wrap_visible(styled, 4)

    assert len(wrapped) == 3
    assert [visible_width(line) for line in wrapped] == [4, 4, 2]
    assert wrapped[0].endswith("\x1b[0m")
    assert wrapped[1].startswith("\x1b[1;32m")


def test_richtext_and_styled_table_alignment() -> None:
    """Verify RichText rendering and aligned table columns with ANSI-styled cells."""
    from kuatiar import RichText, TextSpan, visible_width

    theme = Theme.builtin_default()
    rt = RichText().push(TextSpan.bold("State: ")).push(TextSpan.link("Docs", "file:///docs"))

    assert rt.visible_width(theme, use_rich=True) == 11
    assert rt.render(theme, use_rich=False) == "State: Docs (file:///docs)"

    rich_rep, rich_out, _ = _build_rich_reporter()
    rich_rep.table(
        {
            "headers": ["Service", "State"],
            "rows": [
                ["sshd", "\x1b[1;32mactive\x1b[0m"],
                ["firewalld", "active"],
            ],
        }
    )

    active_lines = [line for line in rich_out.getvalue().splitlines() if "active" in line]
    assert len(active_lines) == 2
    assert visible_width(active_lines[0]) == visible_width(active_lines[1])
