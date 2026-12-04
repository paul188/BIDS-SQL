"""
participant_columns.py
----------------------
Which participants.tsv column fills which bids_participants column.

BIDS names the columns in lower case ("age", "sex"), but many datasets write
"Age", "AGE", "Gender" or "Handedness". Those are the same columns: a header
is matched whatever its case. Before 2026-12-04 the match was exact, and the
ages of 108 OpenNeuro datasets stayed in `extra` with the age column empty.

"group" is the exception: it fills the diagnosis only when written exactly
so, as before. Its values often name cohorts, not diagnoses (older_adult,
o/y), and a case-blind match would add more of them to the diagnosis column.
"""

from __future__ import annotations

import math
from enum import Enum
from typing import Dict, Mapping, Optional, Tuple


class ParticipantColumn(str, Enum):
    """The bids_participants columns filled from participants.tsv."""
    AGE = "age"
    SEX = "sex"
    HANDEDNESS = "handedness"
    DIAGNOSIS = "diagnosis"


# The headers of each column, in order of preference: the first one with a
# value wins ("sex" before "gender").
HEADERS: Dict[ParticipantColumn, Tuple[str, ...]] = {
    ParticipantColumn.AGE: ("age",),
    ParticipantColumn.SEX: ("sex", "gender"),
    ParticipantColumn.HANDEDNESS: ("handedness",),
    ParticipantColumn.DIAGNOSIS: ("diagnosis", "group", "pathology"),
}

# Headers matched only in exactly this spelling (see the module text).
EXACT_ONLY = frozenset({"group"})

_EMPTY = frozenset({"n/a", "nan", "", "none"})


def clean(value: object) -> Optional[str]:
    """The cell as text, or None for an empty cell ("n/a", NaN, blank)."""
    if value is None:
        return None
    text = str(value).strip()
    return None if text.lower() in _EMPTY else text


def column_of(header: str) -> Optional[ParticipantColumn]:
    """The column *header* fills, or None for a column kept in `extra`."""
    for column, names in HEADERS.items():
        for name in names:
            if header == name or (name not in EXACT_ONLY and header.strip().lower() == name):
                return column
    return None


def split_row(row: Mapping[str, object]) -> Tuple[Dict[ParticipantColumn, Optional[str]], Dict[str, str]]:
    """(the value of each column, the other cells) of one participants.tsv row.

    participant_id is neither: the caller reads it. Of two headers for one
    column ("age" and "Age"), the lower-case BIDS name wins, then the order
    of HEADERS.
    """
    sources, extra = split_row_with_headers(row)
    return {column: (found[1] if found else None) for column, found in sources.items()}, extra


def split_row_with_headers(row: Mapping[str, object]
                           ) -> Tuple[Dict[ParticipantColumn, Optional[Tuple[str, str]]], Dict[str, str]]:
    """As split_row, with each value's header: {column: (header, value) or None}."""
    found: Dict[ParticipantColumn, Dict[str, Optional[str]]] = {c: {} for c in ParticipantColumn}
    extra: Dict[str, str] = {}
    for header, value in row.items():
        if header == "participant_id":
            continue
        column = column_of(header)
        if column is None:
            cell = clean(value)
            if cell is not None:
                extra[header] = cell
            continue
        found[column][header] = clean(value)

    def preferred(column: ParticipantColumn) -> Optional[Tuple[str, str]]:
        cells = found[column]
        for name in HEADERS[column]:
            cell = cells.get(name)
            if cell is not None:
                return name, cell
        for name in HEADERS[column]:
            for header, cell in cells.items():
                if cell is not None and header.strip().lower() == name:
                    return header, cell
        return None

    return {column: preferred(column) for column in ParticipantColumn}, extra


def age_value(text: Optional[str]) -> Optional[float]:
    """The age in years when the cell is a plain number, else None ("25-30", "adult")."""
    if text is None:
        return None
    try:
        age = float(text)
    except ValueError:
        return None
    return age if math.isfinite(age) else None
