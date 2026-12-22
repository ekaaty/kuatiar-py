##
# @file __init__.py
# @brief Public API exports for the Kuatiar terminal formatting library.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from kuatiar.colorscheme import (
    resolve_scheme_file,
    scheme_search_dirs,
    theme_cache_path,
    validate_scheme_name,
)
from kuatiar.console import (
    ConsoleReporter,
    ReporterOptions,
    RichText,
    SpanKind,
    TextSpan,
    TitleOptions,
)
from kuatiar.defaults import (
    STYLE_DEFAULTS,
    default_palette,
    default_style_modifiers,
)
from kuatiar.protocol import (
    PROTOCOL_VERSION,
    OutputMode,
    ProtocolEnvelope,
    parse_output_mode,
    resolve_output_mode,
)
from kuatiar.style import visible_width, wrap_visible
from kuatiar.symbols import Symbol
from kuatiar.theme import (
    MAX_THEME_BYTES,
    Theme,
    ThemeLoadError,
    contrast_foreground,
    normalize_color_value,
)

__all__ = [
    "MAX_THEME_BYTES",
    "PROTOCOL_VERSION",
    "STYLE_DEFAULTS",
    "ConsoleReporter",
    "OutputMode",
    "ProtocolEnvelope",
    "ReporterOptions",
    "RichText",
    "SpanKind",
    "Symbol",
    "TextSpan",
    "Theme",
    "ThemeLoadError",
    "TitleOptions",
    "contrast_foreground",
    "default_palette",
    "default_style_modifiers",
    "normalize_color_value",
    "parse_output_mode",
    "resolve_output_mode",
    "resolve_scheme_file",
    "scheme_search_dirs",
    "theme_cache_path",
    "validate_scheme_name",
    "visible_width",
    "wrap_visible",
]
