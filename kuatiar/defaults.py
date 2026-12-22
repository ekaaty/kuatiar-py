##
# @file defaults.py
# @brief Built-in Breeze fallback palette, typographic modifiers, and KDE color mappings.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ColorMappingRule:
    """Mapping from KDE .colors / Konsole .colorscheme INI keys to semantic tokens."""

    tokens: tuple[str, ...]
    ini_keys: tuple[str, ...]
    fallback: str


KDE_COLOR_RULES: tuple[ColorMappingRule, ...] = (
    ColorMappingRule(
        tokens=("default", "file", "white"),
        ini_keys=("Colors:View.ForegroundNormal", "Foreground.Color"),
        fallback="#fcfcfc",
    ),
    ColorMappingRule(
        tokens=("bg_normal",),
        ini_keys=("Colors:View.BackgroundNormal", "Background.Color"),
        fallback="#232629",
    ),
    ColorMappingRule(
        tokens=("bg_alt",),
        ini_keys=("Colors:View.BackgroundAlternate", "BackgroundIntense.Color"),
        fallback="#31363b",
    ),
    ColorMappingRule(
        tokens=("gray", "muted", "title_5"),
        ini_keys=("Colors:View.ForegroundInactive", "Color0Intense.Color"),
        fallback="#a1a9b1",
    ),
    ColorMappingRule(
        tokens=("border",),
        ini_keys=("Colors:Window.ForegroundInactive", "Colors:View.ForegroundInactive"),
        fallback="#6c737a",
    ),
    ColorMappingRule(
        tokens=("title_0", "title_1", "title_3", "title_4", "highlight", "cyan"),
        ini_keys=("Colors:View.DecorationFocus", "Color6.Color"),
        fallback="#3daee9",
    ),
    ColorMappingRule(
        tokens=("title_2", "info", "link", "folder", "blue"),
        ini_keys=("Colors:View.ForegroundLink", "Color4.Color"),
        fallback="#1d99f3",
    ),
    ColorMappingRule(
        tokens=("success", "green"),
        ini_keys=("Colors:View.ForegroundPositive", "Color2.Color"),
        fallback="#27ae60",
    ),
    ColorMappingRule(
        tokens=("warning", "object", "yellow"),
        ini_keys=("Colors:View.ForegroundNeutral", "Color3.Color"),
        fallback="#f67400",
    ),
    ColorMappingRule(
        tokens=("error", "critical", "red"),
        ini_keys=("Colors:View.ForegroundNegative", "Color1.Color"),
        fallback="#da4453",
    ),
    ColorMappingRule(
        tokens=("debug", "magenta"),
        ini_keys=("Colors:View.ForegroundVisited", "Color5.Color"),
        fallback="#9b59b6",
    ),
)

STYLE_DEFAULTS: dict[str, str] = {
    "border": "none",
    "critical": "bold",
    "debug": "italic",
    "default": "none",
    "error": "bold",
    "file": "none",
    "folder": "none",
    "gray": "none",
    "highlight": "bold",
    "info": "none",
    "link": "bold",
    "muted": "none",
    "object": "none",
    "success": "bold",
    "title_0": "bold",
    "title_1": "bold",
    "title_2": "bold",
    "title_3": "dim",
    "title_4": "dim",
    "title_5": "dim",
    "warning": "bold",
}


def default_palette() -> dict[str, str]:
    """Return a fresh copy of the built-in Breeze color tokens."""
    palette: dict[str, str] = {}
    for rule in KDE_COLOR_RULES:
        for token in rule.tokens:
            palette[token] = rule.fallback
    return palette


def default_style_modifiers() -> dict[str, str]:
    """Return a fresh copy of the default typographic modifiers."""
    return dict(STYLE_DEFAULTS)
