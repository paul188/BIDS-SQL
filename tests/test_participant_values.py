import math

from input_pipeline import participant_values

COLUMNS = ["participant_id", "age", "gender", "group", "Notes"]
LONG_GENDER = "A gender that is neither exclusively male or exclusively female"


def test_short_values_go_to_their_columns():
    row = {"participant_id": "sub-01", "age": "19", "gender": "Female", "group": "HC", "Notes": "ok"}
    assert participant_values(row, COLUMNS) == {
        "participant_id": "sub-01", "age": 19.0, "sex": "Female", "handedness": None,
        "diagnosis": "hc", "extra": {"Notes": "ok"}}


def test_a_value_longer_than_its_column_goes_to_extra_under_its_own_name():
    row = {"participant_id": "sub-31", "age": "20", "gender": LONG_GENDER, "group": math.nan, "Notes": math.nan}
    values = participant_values(row, COLUMNS)
    assert values["sex"] is None
    assert values["extra"] == {"gender": LONG_GENDER}


def test_diagnosis_has_its_own_longer_limit():
    text = "x" * 120
    values = participant_values({"participant_id": "sub-01", "group": text}, ["participant_id", "group"])
    assert values["diagnosis"] == text
    assert values["extra"] is None
    values = participant_values({"participant_id": "sub-01", "group": "y" * 201}, ["participant_id", "group"])
    assert values["diagnosis"] is None
    assert values["extra"] == {"group": "y" * 201}


def test_an_empty_sex_column_leaves_gender_to_fill_the_sex():
    row = {"participant_id": "sub-01", "sex": math.nan, "gender": "F"}
    assert participant_values(row, ["participant_id", "sex", "gender"])["sex"] == "F"


def test_headers_match_whatever_their_case():
    row = {"participant_id": "sub-01", "Age": "71", "Gender": "M", "Group": "PD"}
    values = participant_values(row, list(row))
    assert (values["age"], values["sex"], values["diagnosis"]) == (71.0, "M", None)
    assert values["extra"] == {"Group": "PD"}


def test_a_participant_id_longer_than_its_column_skips_the_row():
    assert participant_values({"participant_id": "sub-" + "1" * 60}, ["participant_id"]) is None
    assert participant_values({"participant_id": "  "}, ["participant_id"]) is None


def test_ages_in_months_are_stored_in_years_and_unknown_units_kept():
    row = {"participant_id": "sub-01", "Age": "6"}
    assert participant_values(row, list(row), 1 / 12)["age"] == 0.5
    values = participant_values(row, list(row), None)
    assert values["age"] is None and values["extra"] == {"Age": "6"}
    values = participant_values({"participant_id": "sub-01", "age": "25-30"}, ["participant_id", "age"])
    assert values["age"] is None and values["extra"] == {"age": "25-30"}
