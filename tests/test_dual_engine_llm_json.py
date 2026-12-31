"""llm_json judgement sole authority is the TS core (169A)."""
from __future__ import annotations

import pytest

from src.common.llm_json import parse_llm_json
from src.dual_engine import llm_json_judgement as contract


def test_gates_judged_by_ts_core():
    assert parse_llm_json("[{'id': 't1',},]") == [{"id": "t1"}]
    assert parse_llm_json('prose {"a": [1, 2]} tail') == [1, 2]
    assert parse_llm_json('```json\n{"b": 1}\n```') == {"b": 1}
    with pytest.raises(ValueError, match="模型没有返回内容"):
        parse_llm_json("   ")
    with pytest.raises(ValueError, match="模型没有返回内容"):
        parse_llm_json(None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="模型输出过长"):
        parse_llm_json("x" * 1_000_001)
    with pytest.raises(ValueError, match="模型输出不是合法 JSON"):
        parse_llm_json("no json here")


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        parse_llm_json('{"a": 1}')
