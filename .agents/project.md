# `.agents/project.md` — Project-Specific Governance & Architecture

> Keep this file concise and focused on repository-specific details not covered in [`AGENTS.md`](../AGENTS.md) or [`.agents/index.md`](index.md).

---

## 1. Project Identity
- **Project Name:** `kuatiar`
- **Primary Language(s) & Toolchain:** Python 3.11+ (`pyproject.toml`, managed via `uv`)
- **Copyright Holder:** `2026 Christian Tosta`
- **SPDX License Identifier:** `Apache-2.0` (code/configs) & `CC-BY-4.0` (documentation)
- **Target Platforms:** Cross-platform (Linux / macOS / Headless CI environments)

---

## 2. Domain Architecture & Directory Layout
- **Core Purpose:** Semantic CLI rendering engine and terminal interface abstractor made primarily for Ekaaty applications, providing bottom-up grid primitives, reporter-agnostic widgets, `stdout`/`stderr` status routing, KDE/Konsole `.colors`/`.colorscheme` theme support (`~/.config/kuatiar/themerc`), and versioned JSONL streaming (`kuatiar.v1`).
- **Key Modules & Files:**
  - `kuatiar/__init__.py` — Public package facade re-exporting core engine, atomic primitives, and widgets
  - `kuatiar/primitives/` — Reporter-agnostic terminal grid model with decoupled style descriptors:
    - `cell.py` (`Cell`, `CellStyle`, `ThemeReader`) — Atomic terminal cell and SGR/OSC 8/WCAG 2.1 contrast style descriptor
    - `span.py` (`Span`, `SpanStyle`, `SpanRole`) — Inline styled text molecule (`plain`, `bold`, `italic`, `code`, `kbd`, `mark`, `link`, `token`)
    - `line.py` (`Line`, `LineStyle`, `LineSource`, `TextAlign`) — Horizontal cell sequence with alignment, indentation, and ANSI-safe rendering
    - `surface.py` (`Surface`, `SurfaceStyle`, `SurfaceSource`) — Two-dimensional padded container with background tinting and left accent bar
    - `ansi.py` & `symbols.py` — Zero-dependency ANSI/OSC escape parser, WCAG 2.1 sRGB contrast, and structural glyph constants
  - `kuatiar/widgets/` — Composed widgets implementing `Widget`:
    - `rule.py` (`Rule`), `title.py` (`Title`, `TitleOptions`), `listitem.py` (`ListItem`, `ListMarker`), `list.py` (`List`, `ListKind`)
    - `pill.py` (`Pill`), `flux.py` (`Flux`), `bar.py` (`Bar`, `BarOptions`, `BarDirection`, `BarStyle`), `progress.py` (`Progress`, `ProgressOptions`, `PercentPlacement`)
    - `textbox.py` (`TextBox`, `TextBoxOptions`), `blockquote.py` (`Blockquote`), `codebox.py` (`CodeBox`, `CodeBoxOptions`), `alert.py` (`Alert`, `AlertKind`)
    - `table.py` (`Table`, `TableData`, `TableStyleConfig`), `json_dump.py` (`JsonDump`)
  - `kuatiar/console/reporter.py` — Core `ConsoleReporter` rendering engine, status routing (`info`, `notice`, `hint`, `success`, `warning`, `error`, `critical`, `debug`), and TTY/headless fallback
  - `kuatiar/console/options.py` — Configuration dataclasses (`ReporterOptions`, `TitleOptions`) for `ConsoleReporter` and section titles
  - `kuatiar/defaults.py` — Built-in Breeze fallback palette (`default_palette`, including `bg_normal` / `bg_alt`), typographic modifiers (`STYLE_DEFAULTS`), and KDE color key mappings
  - `kuatiar/theme.py` — Native INI theme parser (`.colors`, `.colorscheme`, `themerc`), `KUATIAR_THEME` resolver, dynamic tinting (`tint_color`, `tint_background`), and `save_to_themerc`
  - `kuatiar/colorscheme.py` — Dynamic FHS and XDG theme discovery (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_DATA_DIRS`, `KUATIAR_SYSCONFDIR`, `KUATIAR_PREFIX`)
  - `kuatiar/protocol.py` — `OutputMode` resolution (`auto`, `rich`, `plain`, `json`), `KUATIAR_OUTPUT`/`NO_COLOR` handling, and `kuatiar.v1` protocol constants
  - `kuatiar/symbols.py` & `kuatiar/style.py` — Compatibility re-exports from `kuatiar.primitives`
  - `examples/showcase.py` — Server telemetry, disk I/O, systemd units, and container status dashboard (`--plain`, `--json`)
  - `tests/` — Autonomous headless unit and integration test suite

---

## 3. Threat Model & Directory Permissions
- **Privilege Boundary:** Runs strictly as an unprivileged library inside the caller's process space; performs no privilege escalation, network I/O, or subprocess execution.
- **Critical Security Invariants:**
  - Never execute user-supplied strings or theme values in a shell (CWE-78).
  - Prevent path traversal (`..`, `/`, `\`) when resolving theme names (`validate_scheme_name` / `resolve_scheme_file`) and bound input sizes to `MAX_THEME_BYTES` (65,536 bytes) when parsing untrusted INI files using a fail-closed posture on malformed syntax or invalid tokens (CWE-22, CWE-400).
  - Ensure zero telemetry and avoid logging or leaking sensitive caller payloads across `stdout`/`stderr` streams.
- **Path Modification Rules:**
  - **Safe to edit on request:** `kuatiar/`, `tests/`, `examples/`, `docs/`
  - **Restricted (requires explicit maintainer approval):** `.github/workflows/`, `pyproject.toml`, `uv.lock`, `REUSE.toml`, `LICENSES/`

---

## 4. Active Roadmap & Known Constraints
- **Current Focus / Milestones:** `v0.9.89 atomic primitives & widget parity with kuatiar (Rust) and kuatiar-go`
- **Architectural Constraints / Non-Goals:**
  - **Constructor & Composition Discipline:** Adhere to [`.agents/best-practices.md`](best-practices.md) — use parameterized `Class(source, style)` constructors, `change(...)` mutators, and keep `kuatiar/primitives/` independent of `Reporter`.
  - **Graceful Degradation:** Must function cleanly when `use_rich=False`, `KUATIAR_OUTPUT=plain`, or `NO_COLOR=1` is set or in non-TTY headless environments, falling back to plain-text output without ANSI escape sequences.
  - **Zero-Config Breeze Fallback & Cache Priority:** Must work out-of-the-box without external files via `Theme.builtin_default()`, while prioritizing `~/.config/kuatiar/themerc` and `KUATIAR_THEME`.
  - **Library Scope:** Must remain a pure presentation/UI abstraction layer without embedding application-specific business logic or CLI flag parsing inside the core package.

---

## 5. Project-Specific Verification Commands
Run these commands to validate changes before opening a PR to `devel`:
- **Format Check:** `uv run ruff format --check .`
- **Lint Check:** `uv run ruff check .`
- **Static Type Check:** `uv run mypy kuatiar tests examples`
- **Test Suite:** `uv run pytest`
- **License Audit:** `uv run reuse lint`
- **Visual / Headless Smoke Check:** `uv run python examples/showcase.py --plain`
