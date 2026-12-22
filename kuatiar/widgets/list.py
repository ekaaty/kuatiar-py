##
# @file list.py
# @brief Container List widget composing ListItem elements.
#
# SPDX-FileCopyrightText: 2026 Christian Tosta
# SPDX-License-Identifier: Apache-2.0
##

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from kuatiar.widgets.listitem import ListItem, ListMarker, ListMarkerKind
from kuatiar.widgets.rule import Reporter


class ListKind(StrEnum):
    """Specifies ordered or unordered list rendering."""

    UNORDERED = "unordered"
    ORDERED = "ordered"


@dataclass(frozen=True)
class List:
    """Renders a collection of strings as ordered or unordered ListItem entries."""

    items: list[str]
    kind: ListKind = ListKind.UNORDERED
    level: int = 0
    custom_symbol: str = ""

    def render(self, r: Reporter) -> None:
        """Emit every item in the List to the given Reporter."""
        for idx, text in enumerate(self.items, start=1):
            if self.kind == ListKind.ORDERED:
                marker = ListMarker(kind=ListMarkerKind.ORDERED, index=idx)
            else:
                marker = ListMarker(kind=ListMarkerKind.BULLET, custom=self.custom_symbol)
            ListItem(message=text, level=self.level, kind=marker).render(r)
