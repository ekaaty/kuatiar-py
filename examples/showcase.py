#!/usr/bin/env python3
##
# @file showcase.py
# @brief Server telemetry, disk I/O, systemd units, and container status dashboard.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

import argparse

from kuatiar import (
    CellStyle,
    CodeBoxOptions,
    ConsoleReporter,
    Line,
    LineSource,
    LineStyle,
    ListItem,
    ListMarker,
    ListMarkerKind,
    OutputMode,
    Pill,
    Span,
    SpanRole,
    Surface,
    SurfaceSource,
    SurfaceStyle,
    Symbol,
    TableData,
    TableStyleConfig,
    TextAlign,
    Theme,
    wrap_visible,
)


def parse_args() -> argparse.Namespace:
    """Parse CLI flags for the Kuatiar telemetry dashboard."""
    parser = argparse.ArgumentParser(description="Kuatiar server telemetry showcase.")
    parser.add_argument(
        "--plain",
        action="store_true",
        help="Disable ANSI rendering and preview plain-text fallback output.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured kuatiar.v1 JSONL output.",
    )
    return parser.parse_args()


def _capacity_bar(ui: ConsoleReporter, percent: int, width: int) -> str:
    pct = max(0, min(percent, 100))
    filled = (pct * width) // 100
    empty = max(width - filled, 0)
    token = "error" if pct >= 90 else ("warning" if pct >= 70 else "info")

    if not ui.is_rich:
        return ("━" * filled) + ("─" * empty)

    line = Line(
        LineSource(
            repeated_glyph=Symbol.LINE_CHAR_SOLID_STRONG,
            repeat_count=filled,
            cell_style=CellStyle.from_token(token, contrast_bg=False),
        ),
        LineStyle(),
    )
    track = Line(
        LineSource(
            repeated_glyph=Symbol.LINE_CHAR_SOLID_THIN,
            repeat_count=empty,
            cell_style=CellStyle.from_token("border", contrast_bg=False),
        ),
        LineStyle(),
    )
    line.cells.extend(track.cells)
    return line.render(ui.theme, True)


def _kv_line(ui: ConsoleReporter, key: str, value_spans: list[Span]) -> str:
    key_span = Span(f"{key}: ", SpanRole.TOKEN, "warning")
    key_span.style = key_span.style.__class__(
        cell=CellStyle(fg="warning", bold=True),
        role=SpanRole.TOKEN,
        arg="warning",
    )
    return Line(
        LineSource(spans=[key_span, *value_spans], theme=ui.theme),
        LineStyle(indent=2, align=TextAlign.LEFT),
    ).render(ui.theme, ui.is_rich)


def _highlight_container_name(ui: ConsoleReporter, full_name: str) -> str:
    parts = full_name.split("-")
    if len(parts) == 3:
        spans = [
            Span(f"{parts[0]}-", SpanRole.PLAIN),
            Span(parts[1], SpanRole.TOKEN, "warning"),
            Span(f"-{parts[2]}", SpanRole.PLAIN),
        ]
        return Line(LineSource(spans=spans, theme=ui.theme), LineStyle()).render(
            ui.theme, ui.is_rich
        )
    return full_name


def _highlight_container_status(ui: ConsoleReporter, status: str) -> str:
    if "healthy" in status:
        prefix, rest = status.split("healthy", 1)
        spans = [
            Span(prefix, SpanRole.PLAIN),
            Span("healthy", SpanRole.TOKEN, "success"),
            Span(rest, SpanRole.PLAIN),
        ]
        return Line(LineSource(spans=spans, theme=ui.theme), LineStyle()).render(
            ui.theme, ui.is_rich
        )
    return status


def _render_cron_alert(ui: ConsoleReporter) -> None:
    fallback_width = ui.terminal_width(2)
    style = SurfaceStyle(
        pad_left=2,
        pad_right=2,
        pad_top=1,
        pad_bottom=1,
        bg_token="error",
        tint_alpha=0.16,
        has_tint=True,
        left_bar_char=Symbol.BLOCK_LEFT_BAR,
        left_bar_token="error",
        line=LineStyle(indent=2),
    )

    header_text = f"{Symbol.ALERT_CAUTION_ICON} CAUTION:" if ui.is_rich else "[CAUTION]"
    header = Span(header_text, SpanRole.TOKEN, "error")
    header.style = header.style.__class__(
        cell=CellStyle(fg="error", bold=True),
        role=SpanRole.TOKEN,
        arg="error",
    )

    body = "Unit `cron.service` is in failed state. Run diagnostic commands below:"
    prefix = f"{header.text} "
    inner_w = style.inner_width(fallback_width)

    lines: list[Line] = [Line()]
    for idx, raw in enumerate(wrap_visible(f"{prefix}{body}", inner_w)):
        if idx == 0:
            rest = raw.removeprefix(prefix)
            spans = [header, Span(f" {rest}", SpanRole.PLAIN)]
            lines.append(Line(LineSource(spans=spans, theme=ui.theme), LineStyle()))
        else:
            lines.append(Line(LineSource(text=raw), LineStyle()))
    lines.append(Line())

    surface = Surface(SurfaceSource(lines=lines), style)
    for rendered in surface.render(ui.theme, ui.is_rich, fallback_width):
        ui.write_stdout(rendered)


def _render_application_pipeline(ui: ConsoleReporter) -> None:
    stages = [
        ("Lint", "success"),
        ("Unit Tests", "success"),
        ("Security Audit", "success"),
        ("Building", "warning"),
        ("Deploy", "gray"),
    ]
    is_rich = ui.is_rich
    pills = [Pill(text=name, bg_token=tok).format_inline(ui.theme, is_rich) for name, tok in stages]
    arrow = f" {ui.color(Symbol.FLUX_ARROW, 'success')} "

    ui.render(
        ListItem(
            message="Application Pipeline:",
            level=1,
            kind=ListMarker(kind=ListMarkerKind.STATUS, status_kind="info"),
        )
    )
    leading = "\n" if is_rich else ""
    ui.write_stdout(f"{leading}    {arrow.join(pills)}\n")


def run_dashboard(mode: OutputMode = OutputMode.AUTO) -> None:
    """Execute the server telemetry dashboard showcase."""
    theme = Theme.default()
    ui = ConsoleReporter(theme=theme, output_mode=mode)

    # 1. System Info
    ui.title("System Info", level=1)
    sys_entries: list[tuple[str, list[Span]]] = [
        ("Static Hostname", [Span("srv-node01.example.internal", SpanRole.BOLD)]),
        ("Operat. System", [Span("Debian GNU/Linux 13 (trixie)", SpanRole.PLAIN)]),
        ("Architecture", [Span("x86_64", SpanRole.PLAIN)]),
        ("Kernel", [Span("Linux 6.12.122+deb13-amd64", SpanRole.PLAIN)]),
        (
            "Processor",
            [Span("AMD EPYC 7763 ", SpanRole.PLAIN), Span("(8 vCPU)", SpanRole.TOKEN, "success")],
        ),
        (
            "Logged User",
            [
                Span("sysadmin ", SpanRole.PLAIN),
                Span("pts/0", SpanRole.TOKEN, "info"),
                Span(" 2026-12-22 08:15 ", SpanRole.PLAIN),
                Span("(2001:db8:85a3::8a2e:370:7334)", SpanRole.TOKEN, "muted"),
            ],
        ),
        ("Uptime", [Span("4 weeks, 2 days, 14 hours, 22 minutes", SpanRole.PLAIN)]),
        (
            "Load",
            [
                Span("0.42", SpanRole.TOKEN, "success"),
                Span(" (1m), ", SpanRole.TOKEN, "muted"),
                Span("0.31", SpanRole.TOKEN, "success"),
                Span(" (5m), ", SpanRole.TOKEN, "muted"),
                Span("0.27", SpanRole.TOKEN, "success"),
                Span(" (15m)", SpanRole.TOKEN, "muted"),
            ],
        ),
        (
            "Processes",
            [
                Span("142", SpanRole.TOKEN, "success"),
                Span(" (root), ", SpanRole.TOKEN, "muted"),
                Span("96", SpanRole.TOKEN, "success"),
                Span(" (user), ", SpanRole.TOKEN, "muted"),
                Span("238", SpanRole.TOKEN, "success"),
                Span(" (total)", SpanRole.TOKEN, "muted"),
            ],
        ),
        (
            "Memory",
            [
                Span("7.4Gi", SpanRole.TOKEN, "success"),
                Span(" used, ", SpanRole.TOKEN, "muted"),
                Span("24Gi", SpanRole.TOKEN, "success"),
                Span(" avail, ", SpanRole.TOKEN, "muted"),
                Span("32Gi", SpanRole.TOKEN, "success"),
                Span(" total", SpanRole.TOKEN, "muted"),
            ],
        ),
        ("Tuned Profile", [Span("throughput-performance", SpanRole.TOKEN, "info")]),
    ]

    for idx, (key, spans) in enumerate(sys_entries):
        if idx == 5:
            ui.write_stdout("")
        ui.write_stdout(_kv_line(ui, key, spans))

    # 2. Disks Statistics
    ui.title("Disks Statistics", level=1)
    disk_cfg = TableStyleConfig(title_level=2)

    ui.table(
        TableData(
            title="Disk Usage",
            headers=["Mount", "Capacity", "Used", "Size (Used / Total)"],
            rows=[
                ["/", _capacity_bar(ui, 72, 26), ui.bold("72%", "warning"), "36G / 50G"],
                ["/boot/efi", _capacity_bar(ui, 8, 26), ui.color(" 8%", "info"), "41M / 512M"],
                [
                    "/var/lib/docker",
                    _capacity_bar(ui, 35, 26),
                    ui.color("35%", "info"),
                    "175G / 500G",
                ],
            ],
        ),
        style=disk_cfg,
    )

    ui.table(
        TableData(
            title="Disk I/O Consume",
            headers=["Device", "tps", "kB_read/s", "kB_w+d/s", "kB_read", "kB_w+d"],
            rows=[
                ["nvme0n1", "48.12", "1940.50", "312.40", "6128490100", "984120450"],
                ["nvme0n1p1", "0.04", "1.12", "0.05", "18420", "9420"],
                ["nvme1n1", "12.65", "420.18", "615.90", "1490231800", "2184901200"],
            ],
        ),
        style=disk_cfg,
    )

    # 3. Services Statuses
    ui.title("Services Statuses", level=1)
    ui.table(
        TableData(
            title="Systemd Units",
            headers=["Unit", "State", "PID", "Memory", "CPU Time"],
            rows=[
                [
                    "docker.service",
                    ui.bold("active (running)", "success"),
                    "1184",
                    "642.0 MiB",
                    "01:42:18",
                ],
                [
                    "sshd.service",
                    ui.bold("active (running)", "success"),
                    "942",
                    "12.4 MiB",
                    "00:03:51",
                ],
                [
                    "wg-quick@wg0.service",
                    ui.bold("active (exited)", "success"),
                    "—",
                    "1.8 MiB",
                    "00:00:02",
                ],
                ["cron.service", ui.bold("failed (exit-code)", "error"), "—", "0 B", "00:00:00"],
            ],
        ),
        style=disk_cfg,
    )

    _render_cron_alert(ui)
    ui.write_stdout("")
    ui.codebox(
        "systemctl status cron.service --no-pager\n"
        'journalctl -u cron.service --since "1 hour ago" --no-pager',
        options=CodeBoxOptions(language="shell", level=2),
    )

    # 4. Running Containers
    ui.title("Running Containers", level=1)
    raw_containers = [
        ("selfheal-monitor-1", "f9d48b23e1d9", "infra7/selfheal:0.2", "Up 5 days (healthy)"),
        ("traefik-proxy-1", "7e2aba385823", "traefik:v2.11", "Up 5 days (healthy)"),
        ("cups-cupsd-1", "17851447edd4", "infra7/cups:latest", "Up 4 weeks (healthy)"),
        ("nextcloud-web-1", "3005e2235f06", "nginx:1.31-alpine-slim", "Up 4 weeks (healthy)"),
        ("nextcloud-cron-1", "7df596e549f2", "infra7/nextcloud:35", "Up 4 weeks (healthy)"),
        ("nextcloud-memcached-1", "9a32fe1d231c", "memcached:1.6-alpine", "Up 4 weeks (healthy)"),
        ("nextcloud-server-1", "42bbfcaa3ea8", "infra7/nextcloud:35", "Up 4 weeks (healthy)"),
        ("postgresql-server-1", "6533023de003", "infra7/postgres:16", "Up 4 weeks (healthy)"),
        ("collabora-code-1", "aef2b7ed5fee", "collabora/code", "Up 4 weeks (healthy)"),
        (
            "sftpgo-server-1",
            "b9397a7d16c4",
            "drakkan/sftpgo:2.7.x-alpine-slim",
            "Up 4 weeks (healthy)",
        ),
    ]
    ui.table(
        TableData(
            title="Docker Containers",
            headers=["Names", "Container ID", "Image", "Status"],
            rows=[
                [
                    _highlight_container_name(ui, name),
                    ui.color(cid, "debug"),
                    ui.color(img, "cyan"),
                    _highlight_container_status(ui, status),
                ]
                for name, cid, img, status in raw_containers
            ],
        ),
        style=disk_cfg,
    )

    # 5. Application Pipeline & Machine Snapshot
    ui.title("Application Pipeline", level=1)
    _render_application_pipeline(ui)
    ui.json_dump(
        {
            "hostname": "srv-node01.example.internal",
            "os": "Debian GNU/Linux 13 (trixie)",
            "architecture": "x86_64",
            "kernel": "Linux 6.12.122+deb13-amd64",
            "uptime": "4w 2d 14h 22m",
            "load": [0.42, 0.31, 0.27],
            "memory_used_gib": 7.4,
            "memory_total_gib": 32.0,
        }
    )
    ui.write_stdout("")


def main() -> None:
    """Entry point for the Kuatiar CLI telemetry dashboard."""
    args = parse_args()
    mode = OutputMode.AUTO
    if args.json:
        mode = OutputMode.JSON
    elif args.plain:
        mode = OutputMode.PLAIN
    run_dashboard(mode=mode)


if __name__ == "__main__":
    main()
