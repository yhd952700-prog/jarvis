"""Selfbuilt-swap shard1: dead src/errors face deleted, not revived.

Evidence (2026-12-30): git grep for src.errors / error_codes /
ErrorCodeRegistry / JarvisErrorCodeError across src+tests+docs found
zero production or test references outside the package itself
(error_value.py docstring mention only; computer lease has its own
get_default_registry). Error authority lives in src/common/error_detail
and coded_error; the 879-line hand-written registry was dead weight.
Half-finished honesty: local delete != public push != CI green.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dead_errors_package_gone():
    assert not (ROOT / "src" / "errors").exists()


def test_dead_errors_not_importable():
    assert importlib.util.find_spec("src.errors") is None
