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
import re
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

# Years per unit of an age column, as participants.json names the unit in
# "Units" or in the "Description" ("Participant age (months)").
_AGE_UNITS = (("year", 1.0), ("month", 1 / 12), ("week", 7 / 365.25), ("day", 1 / 365.25))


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


def age_value(text: Optional[str], years_per_unit: Optional[float] = 1.0) -> Optional[float]:
    """The age in years when the cell is a plain number, else None ("25-30", "adult").

    *years_per_unit* from age_unit(); None (a unit that is not a time) gives None.
    """
    if text is None or years_per_unit is None:
        return None
    try:
        age = float(text)
    except ValueError:
        return None
    return age * years_per_unit if math.isfinite(age) else None


def age_unit(sidecar: Mapping[str, object]) -> Optional[float]:
    """Years per unit of the age column described in participants.json.

    1.0 when no unit is given (BIDS ages are in years); None when the unit is
    one this does not know.
    """
    for header, entry in sidecar.items():
        if column_of(str(header)) is not ParticipantColumn.AGE or not isinstance(entry, Mapping):
            continue
        units = str(entry.get("Units") or "").lower()
        # In a description only "in months" / "(months)": "on the day of the scan" is no unit.
        description = str(entry.get("Description") or "").lower()
        for text, before in ((units, r"\b"), (description, r"(?:\bin\s+|\(\s*)")):
            for unit, years in _AGE_UNITS:
                if re.search(rf"{before}{unit}s?\b", text):
                    return years
        if units.strip():
            return None
    return 1.0
