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
  - `kuatiar/defaults.py` — Built-in Breeze fallback palette (`default_palette`), typographic modifiers (`STYLE_DEFAULTS`), and KDE color key mappings
  - `kuatiar/theme.py` — Native INI theme parser (`.colors`, `.colorscheme`, `themerc`), `KUATIAR_THEME` resolver, WCAG luminance contrast (`contrast_foreground`), and Rich Theme adapter
  - `kuatiar/colorscheme.py` — Dynamic FHS and XDG theme discovery (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_DATA_DIRS`, `KUATIAR_SYSCONFDIR`, `KUATIAR_PREFIX`)
  - `kuatiar/protocols.py` — `OutputMode` resolution (`auto`, `rich`, `plain`, `json`), `KUATIAR_OUTPUT`/`NO_COLOR` handling, and `kuatiar.v1` JSONL envelope
  - `kuatiar/symbols.py` — Isolated structural glyphs, horizontal line characters, and status markers (including `STATUS_HINT = "⟡"`)
  - `kuatiar/console/table.py` — Dynamic N-column table style resolution and renderer
  - `kuatiar/console/widgets.py` — Specialized visual components (two-line WCAG `render_flux_diagram` and syntax-highlighted `render_json_dump`)
  - `examples/showcase.py` — Interactive, `--plain`, and `--json` visual demonstration script
  - `tests/` — Autonomous headless unit and integration test suite
- **State & Configuration Paths:**
  - **System-wide themes (resolved dynamically):** `$KUATIAR_SYSCONFDIR/kuatiar/themes/`, `$KUATIAR_PREFIX/share/{kuatiar/themes,color-schemes,konsole}/`, and `$XDG_DATA_DIRS/{kuatiar/themes,color-schemes,konsole}/`
  - **User themes & compiled cache:** `~/.config/kuatiar/themes/`, `~/.local/share/{color-schemes,konsole}/`, and `~/.config/kuatiar/themerc`

---

## 3. Threat Model & Directory Permissions
- **Privilege Boundary:** Runs strictly as an unprivileged library inside the caller's process space; performs no privilege escalation, network I/O, or subprocess execution.
- **Critical Security Invariants:**
  - Never execute user-supplied strings or theme values in a shell (CWE-78).
  - Prevent path traversal (`..`, `/`, `\`) when resolving theme names (`validate_scheme_name` / `resolve_scheme_file`) and bound input sizes to `MAX_THEME_BYTES` (65,536 bytes) when parsing untrusted INI files using a fail-closed posture on malformed syntax or invalid tokens (CWE-22, CWE-400).
  - Ensure zero telemetry and avoid logging or leaking sensitive caller payloads across `stdout`/`stderr` streams.
- **Path Modification Rules:**
  - **Safe to edit on request:** `kuatiar/`, `tests/`, `examples/`, `docs/`
