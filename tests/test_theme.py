##
# @file test_theme.py
# @brief Unit tests for Kuatiar INI theme loading, tinting, WCAG 2.1 contrast, and validation.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from pathlib import Path

import pytest

from kuatiar.colorscheme import resolve_scheme_file
from kuatiar.theme import (
    MAX_THEME_BYTES,
    Theme,
    ThemeLoadError,
    contrast_foreground,
)


def test_builtin_default_theme() -> None:
    """Ensure built-in Breeze theme loads in-memory with expected defaults."""
    theme = Theme.builtin_default()
    assert theme.name == "Default"
    assert theme.color("title_0", "") == "#3daee9"
    assert theme.color("bg_normal", "") == "#232629"
    assert theme.color("bg_alt", "") == "#31363b"
    assert theme.get("success", "") == "bold #27ae60"


def test_theme_tinting_and_themerc_persistence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify tint_color, tint_background, and save_to_themerc round-trip."""
    theme = Theme.builtin_default()
    assert theme.tint_background("info", 0.0) == "#232629"
    assert theme.tint_background("info", 1.0) == "#1d99f3"
    tinted = theme.tint_background("info", 0.16)
    assert tinted.startswith("#") and len(tinted) == 7 and tinted != "#232629"

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    saved = theme.save_to_themerc()
    assert saved.is_file()
    reloaded = Theme.from_file(saved)
    assert reloaded.name == "Default"
    assert reloaded.color("bg_normal", "") == "#232629"


def test_parse_kde_colors_and_styles() -> None:
    """Parse KDE .colors RGB triplets, hex colors, and [Kuatiar:Styles]."""
    raw_ini = (
        b"[General]\n"
        b"Name=VinylDark\n\n"
        b"[Colors:View]\n"
        b"ForegroundNormal=239,240,241\n"
        b"BackgroundNormal=20,22,24\n"
        b"DecorationFocus=#00bcd4\n"
        b"ForegroundPositive=39,174,96\n\n"
        b"[Kuatiar:Styles]\n"
        b"info=italic\n"
    )
    theme = Theme.from_bytes(raw_ini, source_name="VinylDark")
    assert theme.name == "VinylDark"
    assert theme.color("default", "") == "#eff0f1"
    assert theme.color("bg_normal", "") == "#141618"
    assert theme.color("title_0", "") == "#00bcd4"
    assert theme.get("info", "") == "italic #1d99f3"


def test_themerc_cache_priority_and_kuatiar_theme_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ensure KUATIAR_THEME overrides ~/.config/kuatiar/themerc, which overrides fallback."""
    cfg_dir = tmp_path / ".config"
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(cfg_dir))
    monkeypatch.delenv("KUATIAR_THEME", raising=False)

    kuatiar_dir = cfg_dir / "kuatiar"
    themes_dir = kuatiar_dir / "themes"
    themes_dir.mkdir(parents=True)

    themerc = kuatiar_dir / "themerc"
    themerc.write_text(
        "[General]\nName=CachedTheme\n[Colors]\ntitle_0=#112233\n[Styles]\ntitle_0=bold\n",
        encoding="utf-8",
    )

    cached = Theme.default()
    assert cached.name == "CachedTheme"
    assert cached.color("title_0", "") == "#112233"

    scheme_file = themes_dir / "EnvScheme.colors"
    scheme_file.write_text(
        "[General]\nName=EnvScheme\n[Colors:View]\nDecorationFocus=#ff00aa\n",
        encoding="utf-8",
    )

    monkeypatch.setenv("KUATIAR_THEME", "EnvScheme")
    overridden = Theme.default()
    assert overridden.name == "EnvScheme"
    assert overridden.color("title_0", "") == "#ff00aa"


def test_theme_path_traversal_blocked() -> None:
    """Enforce CWE-22 path traversal rejection on scheme names."""
    with pytest.raises(ThemeLoadError, match="path traversal"):
        Theme.load("..secret")
    with pytest.raises(ValueError, match="path traversal"):
        resolve_scheme_file("subdir/theme")


def test_theme_rejects_oversized_payload() -> None:
    """Enforce CWE-400 upper size bound on theme INI input."""
    oversized = b"a" * (MAX_THEME_BYTES + 1)
    with pytest.raises(ThemeLoadError, match="exceeds maximum size"):
        Theme.from_bytes(oversized, source_name="huge")


def test_theme_rejects_invalid_ini_syntax() -> None:
    """Ensure malformed INI raises ThemeLoadError."""
    with pytest.raises(ThemeLoadError, match="Malformed INI syntax"):
        Theme.from_bytes(b"broken_line_without_section_or_equals", source_name="broken")


def test_wcag21_contrast_foreground() -> None:
    """Verify WCAG 2.1 sRGB luminance foreground selection (#181a1c vs #ffffff)."""
    assert contrast_foreground("#ffffff") == "#181a1c"
    assert contrast_foreground("#3daee9") == "#181a1c"
    assert contrast_foreground("#27ae60") == "#181a1c"
    assert contrast_foreground("#1a1a1a") == "#ffffff"


def test_theme_missing_raises_error() -> None:
    """Ensure requesting a non-existent scheme fails closed."""
    with pytest.raises(ThemeLoadError, match="not found"):
        Theme.load("non-existent-theme-xyz")
