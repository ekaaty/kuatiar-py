##
# @file test_primitives_and_widgets.py
# @brief Unit tests for atomic grid primitives (Cell, Span, Line, Surface) and composed widgets.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

import io
import json

from kuatiar import (
    AlertKind,
    BarDirection,
    BarOptions,
    BarStyle,
    Cell,
    CellStyle,
    CodeBoxOptions,
    ConsoleReporter,
    Line,
    LineSource,
    LineStyle,
    List,
    ListKind,
    OutputMode,
    PercentPlacement,
    Progress,
    ProgressOptions,
    Rule,
    Span,
    SpanRole,
    Surface,
    SurfaceSource,
    SurfaceStyle,
    TableData,
    TextAlign,
    TextBoxOptions,
    Theme,
    ThresholdBand,
    TitleOptions,
    visible_width,
)


def _reporters(
    width: int = 60,
) -> tuple[ConsoleReporter, io.StringIO, ConsoleReporter, io.StringIO]:
    plain_out = io.StringIO()
    plain_ui = ConsoleReporter(
        theme=Theme.builtin_default(),
        stdout=plain_out,
        stderr=io.StringIO(),
        use_rich=False,
        width=width,
    )
    rich_out = io.StringIO()
    rich_ui = ConsoleReporter(
        theme=Theme.builtin_default(),
        stdout=rich_out,
        stderr=io.StringIO(),
        use_rich=True,
        width=width,
    )
    return plain_ui, plain_out, rich_ui, rich_out


def test_primitives_cell_span_line_and_surface() -> None:
    """Verify atomic Cell, Span, Line, and Surface construction, mutation, and rendering."""
    theme = Theme.builtin_default()

    cell = Cell("A", CellStyle.from_token("info"))
    assert cell.width == 1
    cell.change(CellStyle.from_token("success"))
    assert cell.style.fg == "success"

    span = Span("Ctrl+C", SpanRole.KBD)
    assert span.render(theme, use_rich=False) == "[Ctrl+C]"
    assert span.visible_width(theme, use_rich=True) == 8
    span.change(SpanRole.CODE)
    assert span.render(theme, use_rich=False) == "`Ctrl+C`"

    link = Span("Docs", SpanRole.LINK, "file:///docs")
    rich_link = link.render(theme, use_rich=True)
    assert "\x1b]8;;file:///docs\x1b\\" in rich_link
    assert visible_width(rich_link) == 4

    line = Line(LineSource(text="OK"), LineStyle(indent=1, align=TextAlign.CENTER, width=6))
    assert line.render(theme, use_rich=False) == "    OK  "
    line.change(LineStyle(indent=0, align=TextAlign.RIGHT, width=5))
    assert line.render(theme, use_rich=False) == "   OK"

    surf = Surface(
        SurfaceSource(wrapped_text="Grid", max_width=20),
        SurfaceStyle(width=12, pad_left=1, pad_right=1),
    )
    rendered = surf.render(theme, use_rich=False, fallback_width=20)
    assert len(rendered) == 1 and visible_width(rendered[0]) == 14
    surf.change(SurfaceStyle(width=16, pad_left=2, pad_right=2))
    assert visible_width(surf.render(theme, use_rich=False, fallback_width=20)[0]) == 18


def test_surfaces_textbox_codebox_blockquote_and_alerts() -> None:
    """Verify TextBox, CodeBox, Blockquote, and Alert widgets in rich and plain modes."""
    plain_ui, plain_out, rich_ui, rich_out = _reporters(width=48)

    rich_ui.textbox(
        "Wrapped rectangular container content",
        TextBoxOptions(
            level=1,
            width=30,
            pad_left=2,
            pad_right=2,
            bg_token="info",
            tint_alpha=0.16,
            has_tint=True,
        ),
    )
    rich_ui.codebox(
        "def main() -> None:\n    pass",
        CodeBoxOptions(language="python", line_numbers=True),
    )
    rich_ui.blockquote("Quoted architectural note.", level=1)
    rich_ui.alert(AlertKind.WARNING, "Check disk space before upgrade.", compact=False)
    rich_ui.alert(AlertKind.TIP, "Inline tip message.", compact=True)

    rich_text = rich_out.getvalue()
    for expected in (
        "python",
        "1 │ ",
        "def main()",
        "Quoted architectural note.",
        "WARNING",
        "TIP",
    ):
        assert expected in rich_text

    for line in rich_text.splitlines():
        if "Wrapped" in line or "rectangular" in line:
            assert visible_width(line) == 32

    plain_ui.alert(AlertKind.NOTE, "Plain alert", compact=True)
    plain_text = plain_out.getvalue()
    assert "[NOTE] Plain alert" in plain_text
    assert "\x1b" not in plain_text


def test_pills_bars_progress_and_lists() -> None:
    """Verify Pill, Bar, Progress threshold bands, TitleOptions, and List widgets."""
    plain_ui, plain_out, _, _ = _reporters(width=60)

    plain_ui.title(
        "Custom Heading", level=2, options=TitleOptions(no_rule_after=True, no_uppercase=True)
    )
    plain_ui.render(List(items=["First", "Second"], kind=ListKind.ORDERED, level=1))
    plain_ui.label("BETA", "info")
    plain_ui.badge("✔", "READY", "success")

    plain_ui.bar(
        BarOptions(
            direction=BarDirection.HORIZONTAL,
            style=BarStyle.FRACTIONAL,
            length=10,
            fill_ratio=0.5,
        )
    )
    plain_ui.bar(
        BarOptions(
            direction=BarDirection.VERTICAL,
            style=BarStyle.STRONG,
            length=3,
            fill_ratio=0.67,
        )
    )

    plain_ui.progress(
        85.0,
        ProgressOptions(max_value=100.0, label="Disk", soft_threshold=70.0, hard_threshold=90.0),
    )
    plain_ui.render(
        Progress(
            50.0,
            ProgressOptions(width=12, percent_placement=PercentPlacement.INSIDE, embedded=True),
        )
    )
    plain_ui.render(
        Progress(
            25.0,
            ProgressOptions(
                width=8,
                percent_placement=PercentPlacement.HIDDEN,
                thresholds=(
                    ThresholdBand(0.0, "info"),
                    ThresholdBand(50.0, "warning"),
                ),
            ),
        )
    )

    out = plain_out.getvalue()
    for expected in (
        "❱ Custom Heading",
        "1. First",
        "2. Second",
        "[ BETA ]",
        "[ ✔ READY ]",
        "█████     ",
        "Disk [████████████████████▌   ]  85%",
        "50%",
    ):
        assert expected in out


def test_all_widgets_emit_valid_jsonl_events() -> None:
    """Verify all 14 widgets emit version=1 kuatiar.v1 JSONL records."""
    out = io.StringIO()
    err = io.StringIO()
    ui = ConsoleReporter(
        theme=Theme.builtin_default(),
        stdout=out,
        stderr=err,
        output_mode=OutputMode.JSON,
    )

    ui.title("Build", level=0)
    ui.status("error", "Boom", ilevel=1)
    ui.item("Task", level=1)
    ui.label("TAG", "info")
    ui.badge("✔", "OK", "success")
    ui.flux_diagram(["A", "B"], label="Flow")
    ui.textbox("Box")
    ui.codebox("x = 1", CodeBoxOptions(language="python"))
    ui.blockquote("Quote", level=1)
    ui.alert(AlertKind.CAUTION, "Danger", compact=True)
    ui.bar(BarOptions(length=10, style=BarStyle.STRONG, color_token="info"))
    ui.progress(40.0, ProgressOptions(max_value=100.0, label="Load"))
    ui.render(Rule(level=1))
    ui.table(TableData(title="T", headers=["K"], rows=[["V"]]))
    ui.json_dump({"component": "core", "ok": True})

    lines = (out.getvalue() + err.getvalue()).strip().splitlines()
    assert len(lines) == 15
    for raw in lines:
        record = json.loads(raw)
        assert record["version"] == 1
        assert record["protocol"] == "kuatiar.v1"
        assert isinstance(record["event"], str)
