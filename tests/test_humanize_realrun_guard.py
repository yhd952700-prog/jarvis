"""Guard: human_format delegates to real humanize (MIT), fail-closed."""
import datetime

import pytest

pytest.importorskip("humanize")

from src.common.human_format import human_ago, human_size


def test_human_size_real_library():
    assert human_size(13726723) == "13.1 MiB"
    assert human_size(0) == "0 Bytes"


def test_human_size_garbage_none():
    assert human_size(True) is None
    assert human_size("big") is None
    assert human_size(-1) is None


def test_human_ago_zh():
    past = datetime.datetime.now() - datetime.timedelta(hours=3)
    out = human_ago(past)
    assert out is not None and "小时" in out
    assert human_ago("yesterday") is None
