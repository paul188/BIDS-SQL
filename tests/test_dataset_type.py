from pathlib import PurePosixPath

from db.models import DatasetType, dataset_type_of


def test_stated_type_decides():
    assert dataset_type_of({"DatasetType": "derivative"}, PurePosixPath("/data/ds006185")) is DatasetType.DERIVATIVE
    assert dataset_type_of({"DatasetType": "raw"}, PurePosixPath("/data/ds/derivatives/x")) is DatasetType.RAW
    assert dataset_type_of({"DatasetType": " Derivative "}) is DatasetType.DERIVATIVE


def test_without_a_known_value_the_path_decides():
    assert dataset_type_of({}, PurePosixPath("/data/ds/derivatives/fmriprep")) is DatasetType.DERIVATIVE
    assert dataset_type_of({"DatasetType": "processed"}, PurePosixPath("/data/ds")) is DatasetType.RAW
    assert dataset_type_of(None) is DatasetType.RAW


def test_generated_by_alone_is_not_a_derivative():
    assert dataset_type_of({"GeneratedBy": [{"Name": "heudiconv"}]}, PurePosixPath("/data/ds")) is DatasetType.RAW
