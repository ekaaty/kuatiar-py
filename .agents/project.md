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
- **Core Purpose:** Semantic CLI rendering engine and terminal interface abstractor made primarily for Ekaaty applications, providing structured hierarchy formatting, `stdout`/`stderr` status routing, KDE/Konsole `.colors`/`.colorscheme` theme support (`~/.config/kuatiar/themerc`), and versioned JSONL streaming (`kuatiar.v1`).
- **Key Modules & Files:**
  - `kuatiar/console/reporter.py` — Core `ConsoleReporter` rendering engine, status routing (`info`, `notice`, `hint`, `success`, `warning`, `error`, `critical`, `debug`), and TTY/headless fallback
  - `kuatiar/console/options.py` — Configuration dataclasses (`ReporterOptions`, `TitleOptions`) for `ConsoleReporter` and section titles
  - `kuatiar/console/specs.py` — Semantic status routing specifications (`StatusSpec`) and line glyph mappings
  - `kuatiar/console/table.py` — Dynamic N-column table style resolution and renderer
  - `kuatiar/console/widgets.py` — Specialized visual components (two-line WCAG `render_flux_diagram` and syntax-highlighted `render_json_dump`)
  - `kuatiar/defaults.py` — Built-in Breeze fallback palette (`default_palette`), typographic modifiers (`STYLE_DEFAULTS`), and KDE color key mappings
  - `kuatiar/theme.py` — Native INI theme parser (`.colors`, `.colorscheme`, `themerc`), `KUATIAR_THEME` resolver, WCAG luminance contrast (`contrast_foreground`), and Rich Theme adapter
  - `kuatiar/colorscheme.py` — Dynamic FHS and XDG theme discovery (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_DATA_DIRS`, `KUATIAR_SYSCONFDIR`, `KUATIAR_PREFIX`)
  - `kuatiar/protocol.py` — `OutputMode` resolution (`auto`, `rich`, `plain`, `json`), `KUATIAR_OUTPUT`/`NO_COLOR` handling, and `kuatiar.v1` JSONL envelope
  - `kuatiar/symbols.py` — Isolated structural glyphs, horizontal line characters, and status markers (including `STATUS_HINT = "⟡"`)
  - `examples/showcase.py` — Interactive, `--plain`, and `--json` visual demonstration script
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
  - **Restricted (requires explicit maintainer approval):** .github/workflows/, pyproject.toml, uv.lock, REUSE.toml, LICENSES/

---

## 4. Active Roadmap & Known Constraints
- **Current Focus / Milestones:** `v0.9.88 release parity with kuatiar (Rust) and kuatiar-go`
- **Architectural Constraints / Non-Goals:**
  - **Graceful Degradation:** Must function cleanly when `use_rich=False`, `KUATIAR_OUTPUT=plain`, or `NO_COLOR=1` is set, or when `rich` is not installed / in non-TTY headless environments, falling back to plain-text output without ANSI escape sequences.
  - **Zero-Config Breeze Fallback & Cache Priority:** Must work out-of-the-box without external files via `Theme.builtin_default()`, while prioritizing `~/.config/kuatiar/themerc` and `KUATIAR_THEME`.
  - **Library Scope:** Must remain a pure presentation/UI abstraction layer without embedding application-specific business logic or CLI flag parsing inside the core package.
- **Current Focus / Milestones:** `release parity with kuatiar (Rust) and kuatiar-go`

---

## 5. Project-Specific Verification Commands
Run these commands to validate changes before opening a PR to `devel`:
- **Format Check:** `uv run ruff format --check .`
- **Lint Check:** `uv run ruff check .`
- **Static Type Check:** `uv run mypy kuatiar tests`
- **Test Suite:** `uv run pytest`
- **License Audit:** `uv run reuse lint`
- **Visual / Headless Smoke Check:** `uv run python examples/showcase.py --plain`
