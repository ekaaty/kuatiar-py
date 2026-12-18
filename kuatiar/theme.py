##
# @file theme.py
# @brief INI theme parser for .colors/.colorscheme files, themerc cache, and Rich styles.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

import configparser
import os
from pathlib import Path
from typing import TYPE_CHECKING

from kuatiar.colorscheme import (
    resolve_scheme_file,
    theme_cache_path,
    validate_scheme_name,
)
from kuatiar.defaults import (
    KDE_COLOR_RULES,
    default_palette,
    default_style_modifiers,
)
from kuatiar.style import contrast_foreground, normalize_color_value

try:
    from rich.theme import Theme as RichTheme

    RICH_THEME_AVAILABLE: bool = True
except ImportError:
    RICH_THEME_AVAILABLE = False

if TYPE_CHECKING:
    from rich.theme import Theme as RichThemeType

MAX_THEME_BYTES: int = 65_536

__all__ = [
    "MAX_THEME_BYTES",
    "Theme",
    "ThemeLoadError",
    "contrast_foreground",
    "normalize_color_value",
]


class ThemeLoadError(ValueError):
    """Raised when a theme INI file cannot be read or fails validation."""


def _is_direct_theme_path(candidate: str) -> bool:
    """Check whether a theme identifier points directly to a filesystem path."""
    path = Path(candidate)
    if path.is_absolute() or candidate.startswith(("./", "../", ".\\", "..\\")):
        return True
    lower = candidate.lower()
    if lower.endswith((".colors", ".colorscheme")) or path.name == "themerc":
        return path.is_file()
    return False


class _CasePreservingConfigParser(configparser.RawConfigParser):
    """INI parser that preserves option key casing (e.g., ForegroundNormal)."""

    def optionxform(self, optionstr: str) -> str:
        return optionstr


class Theme:
    """Semantic color and typographic modifier palette loaded from INI schemes."""

    def __init__(
        self,
        name: str,
        colors: dict[str, str] | None = None,
        styles: dict[str, str] | None = None,
    ) -> None:
        self.name: str = name
        self._colors: dict[str, str] = dict(colors) if colors is not None else default_palette()
        self._styles: dict[str, str] = (
            dict(styles) if styles is not None else default_style_modifiers()
        )

    def get(self, token: str, fallback: str = "default") -> str:
        """Return combined style expression (modifier + color) or raw color for a token."""
        if token in self._colors:
            color_val = self._colors[token]
            mod = self._styles.get(token, "")
            if mod and mod != "none":
                return f"{mod} {color_val}"
            return color_val

        if token in self._styles:
            return self._styles[token]

        if fallback in self._colors:
            color_val = self._colors[fallback]
            mod = self._styles.get(fallback, "")
            if mod and mod != "none":
                return f"{mod} {color_val}"
            return color_val

        return fallback

    def color(self, token: str, fallback: str = "#fcfcfc") -> str:
        """Return the raw hex color for a semantic token, falling back if absent."""
        val = self._colors.get(token, "")
        return val if val else fallback

    def to_mapping(self) -> dict[str, str]:
        """Return a shallow copy of all semantic token-to-style expressions."""
        all_keys = set(self._colors.keys()) | set(self._styles.keys())
        return {key: self.get(key, "") for key in sorted(all_keys)}

    def to_rich_theme(self) -> RichThemeType | None:
        """Build a native Rich Theme instance from loaded semantic tokens."""
        if not RICH_THEME_AVAILABLE:
            return None
        return RichTheme(self.to_mapping())

    @classmethod
    def builtin_default(cls) -> Theme:
        """Construct the in-memory Breeze fallback theme without disk I/O."""
        return cls(
            name="Default",
            colors=default_palette(),
            styles=default_style_modifiers(),
        )

    @classmethod
    def from_bytes(cls, raw_bytes: bytes, source_name: str = "memory") -> Theme:
        """Parse a KDE .colors, Konsole .colorscheme, or compiled themerc INI payload."""
        if len(raw_bytes) > MAX_THEME_BYTES:
            raise ThemeLoadError(
                f"Theme {source_name!r} exceeds maximum size of {MAX_THEME_BYTES} bytes."
            )

        try:
            decoded = raw_bytes.decode("utf-8")
        except UnicodeDecodeError as err:
            raise ThemeLoadError(f"Theme {source_name!r} is not valid UTF-8.") from err

        parser = _CasePreservingConfigParser(strict=False, interpolation=None)
        try:
            parser.read_string(decoded, source=source_name)
        except configparser.Error as err:
            raise ThemeLoadError(f"Malformed INI syntax in theme {source_name!r}.") from err

        theme_name = source_name
        if parser.has_section("General"):
            raw_name = parser.get("General", "Name", fallback="").strip()
            if raw_name:
                theme_name = raw_name

        colors = default_palette()
        styles = default_style_modifiers()

        # Format 1: Compiled cache (~/.config/kuatiar/themerc) with flat [Colors] and [Styles].
        if parser.has_section("Colors"):
            for key, raw_val in parser.items("Colors"):
                norm = normalize_color_value(raw_val)
                if norm is not None:
                    colors[key.strip().lower()] = norm
            if parser.has_section("Styles"):
                for key, raw_val in parser.items("Styles"):
                    styles[key.strip().lower()] = raw_val.strip().lower()
            return cls(name=theme_name, colors=colors, styles=styles)

        # Format 2: KDE .colors ([Colors:*]) or Konsole .colorscheme ([Foreground], [ColorN]).
        for rule in KDE_COLOR_RULES:
            for ini_key in rule.ini_keys:
                if "." not in ini_key:
                    continue
                sec_name, prop_name = ini_key.split(".", 1)
                if not parser.has_option(sec_name, prop_name):
                    continue
                norm = normalize_color_value(parser.get(sec_name, prop_name))
                if norm is not None:
                    for token in rule.tokens:
                        colors[token] = norm
                    break

        if parser.has_section("Kuatiar:Styles"):
            for key, raw_val in parser.items("Kuatiar:Styles"):
                styles[key.strip().lower()] = raw_val.strip().lower()

        return cls(name=theme_name, colors=colors, styles=styles)

    @classmethod
    def from_file(cls, path: Path | str) -> Theme:
        """Load and parse an INI theme file from disk with bounded size reading."""
        target = Path(path)
        try:
            stat_res = target.stat()
        except OSError as err:
            raise ThemeLoadError(f"Unable to stat theme file {str(target)!r}.") from err

        if stat_res.st_size > MAX_THEME_BYTES:
            raise ThemeLoadError(
                f"Theme file {str(target)!r} exceeds maximum size of {MAX_THEME_BYTES} bytes."
            )

        try:
            raw_bytes = target.read_bytes()
        except OSError as err:
            raise ThemeLoadError(f"Unable to read theme file {str(target)!r}.") from err

        return cls.from_bytes(raw_bytes, source_name=target.stem)

    @classmethod
    def load(cls, name: str) -> Theme:
        """Resolve a named theme or direct file path as an in-memory override."""
        trimmed = name.strip()
        if not trimmed:
            return cls.default()

        if _is_direct_theme_path(trimmed):
            return cls.from_file(trimmed)

        try:
            validate_scheme_name(trimmed)
        except ValueError as err:
            raise ThemeLoadError(str(err)) from err

        try:
            scheme_path = resolve_scheme_file(trimmed)
            return cls.from_file(scheme_path)
        except FileNotFoundError:
            if trimmed.lower() == "default":
                return cls.builtin_default()
            raise ThemeLoadError(f"Theme {name!r} not found.") from None

    @classmethod
    def default(cls, theme_name: str | None = None) -> Theme:
        """Resolve active theme via priority chain or explicit name override.

        Priority chain when theme_name is None:
        1. KUATIAR_THEME environment variable (scheme name or direct file path)
        2. Compiled cache (~/.config/kuatiar/themerc)
        3. Discovered 'Default' scheme or built-in Breeze fallback
        """
        if theme_name is not None:
            return cls.load(theme_name)

        env_theme = os.environ.get("KUATIAR_THEME", "").strip()
        if env_theme:
            try:
                return cls.load(env_theme)
            except ThemeLoadError:
                pass

        cache_file = theme_cache_path()
        if cache_file is not None and cache_file.is_file():
            try:
                return cls.from_file(cache_file)
            except ThemeLoadError:
                pass

        try:
            default_file = resolve_scheme_file("Default")
            return cls.from_file(default_file)
        except (FileNotFoundError, ThemeLoadError):
            pass

        return cls.builtin_default()
