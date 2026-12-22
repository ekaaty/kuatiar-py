##
# @file colorscheme.py
# @brief Dynamic FHS and XDG colorscheme discovery for .colors and .colorscheme files.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

import os
from pathlib import Path
import stat
import sys
import sysconfig


def is_regular_file(path: Path) -> bool:
    """Return True only if path resolves to a regular file (not FIFO/device/dir)."""
    try:
        return stat.S_ISREG(path.stat().st_mode)
    except OSError:
        return False


def validate_scheme_name(name: str) -> None:
    """Reject empty names and path traversal sequences (CWE-22)."""
    trimmed = name.strip()
    if not trimmed:
        raise ValueError("Theme name cannot be empty.")
    if "/" in trimmed or "\\" in trimmed or ".." in trimmed:
        raise ValueError(f"Invalid theme name {name!r}: path traversal not allowed.")


def _resolve_xdg_config_home() -> Path | None:
    """Resolve XDG_CONFIG_HOME or fall back to ~/.config."""
    env = os.environ.get("XDG_CONFIG_HOME", "").strip()
    if env:
        return Path(env)
    try:
        return Path.home() / ".config"
    except RuntimeError:
        return None


def _resolve_xdg_data_home() -> Path | None:
    """Resolve XDG_DATA_HOME or fall back to ~/.local/share."""
    env = os.environ.get("XDG_DATA_HOME", "").strip()
    if env:
        return Path(env)
    try:
        return Path.home() / ".local" / "share"
    except RuntimeError:
        return None


def _resolve_data_roots() -> list[Path]:
    """Resolve FHS and XDG data root directories dynamically."""
    roots: list[Path] = []

    prefix = os.environ.get("KUATIAR_PREFIX", "").strip()
    if prefix:
        roots.append(Path(prefix) / "share")
    else:
        data_prefix = sysconfig.get_path("data")
        if data_prefix:
            roots.append(Path(data_prefix) / "share")

    xdg_data = os.environ.get("XDG_DATA_DIRS", "").strip()
    if xdg_data:
        for entry in xdg_data.split(os.pathsep):
            trimmed = entry.strip()
            if trimmed:
                roots.append(Path(trimmed))
    elif os.name != "nt":
        roots.extend([Path("/usr/local/share"), Path("/usr/share")])

    return roots


def theme_cache_path() -> Path | None:
    """Return the path to the CLI-compiled theme cache (~/.config/kuatiar/themerc)."""
    cfg_home = _resolve_xdg_config_home()
    if cfg_home is None:
        return None
    return cfg_home / "kuatiar" / "themerc"


def scheme_search_dirs() -> list[Path]:
    """Return ordered XDG and FHS directories searched for theme files."""
    dirs: list[Path] = []
    seen: set[Path] = set()

    def add_dir(candidate: Path | None) -> None:
        if candidate is None:
            return
        normalized = Path(os.path.normpath(str(candidate)))
        if normalized not in seen:
            seen.add(normalized)
            dirs.append(normalized)

    cfg_home = _resolve_xdg_config_home()
    if cfg_home is not None:
        add_dir(cfg_home / "kuatiar" / "themes")

    data_home = _resolve_xdg_data_home()
    if data_home is not None:
        add_dir(data_home / "kuatiar" / "themes")
        add_dir(data_home / "color-schemes")
        add_dir(data_home / "konsole")

    sysconf_env = os.environ.get("KUATIAR_SYSCONFDIR", "").strip()
    if sysconf_env:
        add_dir(Path(sysconf_env) / "kuatiar" / "themes")
    elif sys.platform != "win32":
        add_dir(Path("/etc/kuatiar/themes"))

    for base in _resolve_data_roots():
        add_dir(base / "kuatiar" / "themes")
        add_dir(base / "color-schemes")
        add_dir(base / "konsole")

    return dirs


def _capitalize_scheme_stem(name: str) -> str:
    """Convert hyphen/underscore separated names to PascalCase (e.g. breeze-dark -> BreezeDark)."""
    parts = [part for part in name.replace("-", " ").replace("_", " ").split(" ") if part]
    return "".join(part[0].upper() + part[1:].lower() for part in parts)


def resolve_scheme_file(name: str) -> Path:
    """Locate a named .colors or .colorscheme file across XDG/FHS directories."""
    validate_scheme_name(name)

    lower = name.lower()
    if lower.endswith((".colors", ".colorscheme")):
        candidates = [name]
    else:
        titled = _capitalize_scheme_stem(name)
        candidates = [f"{name}.colors", f"{name}.colorscheme"]
        if titled != name:
            candidates.extend([f"{titled}.colors", f"{titled}.colorscheme"])

    for directory in scheme_search_dirs():
        for filename in candidates:
            full_path = directory / filename
            if is_regular_file(full_path):
                return full_path

    raise FileNotFoundError(f"Colorscheme {name!r} not found in XDG/FHS search paths.")
