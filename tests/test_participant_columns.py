import math

import pytest

from participant_columns import ParticipantColumn, age_unit, age_value, column_of, split_row

AGE, SEX, HANDEDNESS, DIAGNOSIS = (ParticipantColumn.AGE, ParticipantColumn.SEX,
                                   ParticipantColumn.HANDEDNESS, ParticipantColumn.DIAGNOSIS)


@pytest.mark.parametrize("header, column", [
    ("age", AGE), ("Age", AGE), ("AGE", AGE), (" Age ", AGE),
    ("sex", SEX), ("Sex", SEX), ("Gender", SEX), ("GENDER", SEX),
    ("Handedness", HANDEDNESS),
    ("diagnosis", DIAGNOSIS), ("Diagnosis", DIAGNOSIS), ("group", DIAGNOSIS),
])
def test_headers_match_whatever_their_case(header, column):
    assert column_of(header) is column


@pytest.mark.parametrize("header", ["Group", "GROUP", "age_group", "Age_at_MRI_(months)", "ScanAge", "agE ses1"])
def test_other_headers_stay_in_extra(header):
    assert column_of(header) is None


def test_ages_written_age_reach_the_age_column():
    values, extra = split_row({"participant_id": "sub-01", "Age": "63", "Gender": "F", "Group": "PD"})
    assert age_value(values[AGE]) == 63.0
    assert values[SEX] == "F"
    assert values[DIAGNOSIS] is None
    assert extra == {"Group": "PD"}


def test_the_bids_name_wins_over_another_spelling():
    values, _ = split_row({"Age": "70", "age": "71"})
    assert values[AGE] == "71"


def test_an_empty_preferred_header_falls_back_to_the_next():
    values, _ = split_row({"sex": "n/a", "gender": "M"})
    assert values[SEX] == "M"
    values, _ = split_row({"sex": math.nan, "Gender": "M"})
    assert values[SEX] == "M"


def test_empty_cells_are_not_kept():
    _, extra = split_row({"participant_id": "sub-01", "notes": "n/a", "site": " Bonn "})
    assert extra == {"site": "Bonn"}


@pytest.mark.parametrize("text, age", [("25", 25.0), ("25.5", 25.5), ("25-30", None), ("adult", None),
                                       ("inf", None), (None, None)])
def test_age_value(text, age):
    assert age_value(text) == age


@pytest.mark.parametrize("sidecar, years", [
    ({}, 1.0),
    ({"age": {"Description": "Age of the participant"}}, 1.0),
    ({"age": {"Description": "Age on the day of the scan"}}, 1.0),
    ({"Age": {"Description": "Participant age (months)", "Units": "months"}}, 1 / 12),
    ({"age": {"Description": "Age in month at time of recording"}}, 1 / 12),
    ({"age": {"Units": "days"}}, 1 / 365.25),
    ({"age": {"Units": "year"}}, 1.0),
    ({"age": {"Units": "decades"}}, None),
    ({"group": {"Units": "months"}}, 1.0),
])
def test_age_unit(sidecar, years):
    assert age_unit(sidecar) == years


def test_age_value_in_a_unit():
    assert age_value("9", 1 / 12) == 0.75
    assert age_value("9", None) is None
