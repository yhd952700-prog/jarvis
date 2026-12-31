"""repay4-next6 guard: dead src/datasets face stays deleted.

Zero production/test imports (git grep src.datasets/DatasetBuilder/
DatasetService outside the package: only a docstring mention in
src.common.data_value). Feedback/learning data authority lives in
src.evaluation / src.common.data_value, not this unwired package.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_datasets_package_deleted():
    assert not (ROOT / "src" / "datasets").exists()


def test_datasets_not_importable():
    assert importlib.util.find_spec("src.datasets") is None
