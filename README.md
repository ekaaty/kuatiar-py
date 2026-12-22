# Kuatiar

Semantic CLI rendering engine and terminal interface abstractor for Ekaaty applications, written in Python.

## Features

- **Atomic Grid Primitives & Decoupled Styles:** Bottom-up terminal rendering model (`Cell`, `Span`, `Line`, `Surface`) paired with decoupled style descriptors (`CellStyle`, `SpanStyle`, `LineStyle`, `SurfaceStyle`) and backend-agnostic `Reporter` / `Widget` protocols.
- **Rich, Plain & JSONL Output Modes:** Renders zero-dependency TrueColor ANSI terminal layouts, degrades cleanly to plain text in non-TTY/headless environments (or when `NO_COLOR` is set), and streams versioned JSONL events (`kuatiar.v1`) for automation.
- **Rich Terminal Widgets:** Includes 14 composed widgets (`Title`, `Rule`, `List`, `ListItem`, `Pill`, `Flux`, `Bar`, `Progress`, `TextBox`, `Blockquote`, `CodeBox`, `Alert`, `Table`, and `JsonDump`).
- **Structured Hierarchy:** Multi-level section headers (`title`), dynamic terminal-width horizontal rules (`line`), and level-aware progression bullets (`item`).
- **Semantic Status Engine:** Standardized status markers (`info`, `notice`, `hint`, `success`, `warning`, `error`, `critical`, `debug`) with automatic `stdout`/`stderr` stream routing.
- **Native KDE & Konsole Theme System:** Built-in Breeze fallback palette with zero-dependency INI parsing (`configparser`) for KDE `.colors`, Konsole `.colorscheme`, and compiled `themerc` caches (`~/.config/kuatiar/themerc`).

## Installation

Add `kuatiar` to your Python environment using `pip`:

```bash
pip install git+https://github.com/ekaaty/kuatiar-py.git
```

## Development Setup

This project targets **Python 3.11+** and uses [**uv**](https://astral.sh) alongside [**REUSE**](https://reuse.software) for license compliance.

### 1. Install `uv`

**Linux and macOS:**

```bash
curl -LsSf https://astral.sh | sh
```

*(Alternatively, on Fedora/RHEL systems, you can install it via `sudo dnf install uv` or `pipx install uv`.)*

### 2. Clone and Sync Dependencies

```bash
git clone https://github.com/ekaaty/kuatiar-py.git
cd kuatiar-py
uv sync
```

### 3. Run Quality Checks and Showcase

```bash
# Check formatting, linting, and strict static types
uv run ruff format --check .
uv run ruff check .
uv run mypy kuatiar tests examples

# Run headless unit tests
uv run pytest

# Audit REUSE & SPDX license compliance
uv run reuse lint

# Run the visual showcase (supports --plain and --json)
uv run python examples/showcase.py
```

## Quick Start

```python
from kuatiar import ConsoleReporter, Theme, ThemeLoadError

try:
    theme = Theme.load("BreezeDark")
except ThemeLoadError:
    theme = Theme.default()

ui = ConsoleReporter(theme=theme)
ui.title("System Check", level=0)
ui.status("info", "Loading configuration...", ilevel=1)
ui.status("hint", "Set KUATIAR_OUTPUT=json for structured JSONL logs.", ilevel=1)
ui.item(f"Theme engine initialized ({theme.name})", level=1)
ui.status("success", "All checks passed.", ilevel=1)

ui.flux_diagram(steps=["Discover", "Validate", "Build", "Publish"], label="Pipeline:")
ui.alert("tip", "Set KUATIAR_OUTPUT=json to emit structured JSONL events.", compact=True)
```

## Configuration & Environment Variables

### Theme Resolution Priority
`Theme.default()` resolves active palettes in the following order:
1. **`KUATIAR_THEME`**: Scheme name (e.g., `BreezeDark`) or direct path to a `.colors` / `.colorscheme` file.
2. **Compiled Cache**: `~/.config/kuatiar/themerc` (`$XDG_CONFIG_HOME/kuatiar/themerc`).
3. **Discovered Default or Built-in Fallback**: Searches XDG and FHS directories (`~/.config/kuatiar/themes`, `~/.local/share/{kuatiar/themes,color-schemes,konsole}`, `$KUATIAR_SYSCONFDIR/kuatiar/themes`, `$KUATIAR_PREFIX/share/...`, `$XDG_DATA_DIRS/...`) before falling back to the in-memory Breeze palette (`Theme.builtin_default()`).

### Output Mode Controls
- **`KUATIAR_OUTPUT`**: Forces rendering mode (`auto`, `rich`, `plain`, or `json`).
- **`NO_COLOR`**: When present in the environment, automatically downgrades `auto` or `rich` output to `plain` mode without ANSI escape sequences (unless `json` mode is explicitly requested).

## License

- **Source Code & Configuration:** Licensed under **Apache-2.0**. See `LICENSES/Apache-2.0.txt`.
- **Documentation:** Licensed under **CC-BY-4.0**. See `LICENSES/CC-BY-4.0.txt`.
