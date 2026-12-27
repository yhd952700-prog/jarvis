"""Engine-check guards (2026-12-27): Go client + optional engine error.

Probes before fix: non-dict/garbage response crashed with
AttributeError/JSONDecodeError instead of fail-closed; response id
never checked (wrong/missing id accepted); error container repr
echoed secrets; hello protocol True==1 accepted and container
go_version / bare-string methods rode into status(); container
method/params/space_id sent verbatim; EngineUnavailableError
container detail/hint rode to the frontend; sha256_file returned
str(container) as a hash and crashed on a string result.
"""
from __future__ import annotations

import io
import json

import pytest

import src.common.go_engine as ge
from src.common.engines import EngineUnavailableError
from src.common.file_hash import sha256_file
from src.common.go_engine import GoEngineUnavailable


class _Fake:
    def __init__(self, line: str) -> None:
        self.stdin = io.StringIO()
        self.stdout = io.StringIO(line)

    def poll(self):
        return None


def _call(monkeypatch, line, method="file.sha256", params=None, space="system"):
    fake = _Fake(line)
    monkeypatch.setattr(ge, "_proc", fake)
    monkeypatch.setattr(ge, "_hello", None)
    return ge.call(method, params or {}, space_id=space), fake


def test_response_shape_fail_closed(monkeypatch):
    for line in ("[1,2]\n", "not json\n", '"text"\n', "123\n"):
        with pytest.raises(GoEngineUnavailable):
            _call(monkeypatch, line)


def test_response_id_must_match(monkeypatch):
    good_id = ge._next_id + 1
    for payload in (
        {"id": good_id + 999, "result": {"sha256": "x"}},
        {"result": {"sha256": "x"}},
        {"id": True, "result": {"sha256": "x"}},
        {"id": str(good_id), "result": {"sha256": "x"}},
    ):
        with pytest.raises(GoEngineUnavailable):
            _call(monkeypatch, json.dumps(payload) + "\n")
    result, _ = _call(
        monkeypatch,
        json.dumps({"id": ge._next_id + 1, "result": {"sha256": "ab"}}) + "\n",
    )
    assert result == {"sha256": "ab"}


def test_error_never_echoes_container(monkeypatch):
    line = json.dumps(
        {"id": ge._next_id + 1, "error": {"secret": "s3cr3t"}}
    ) + "\n"
    with pytest.raises(GoEngineUnavailable) as exc:
        _call(monkeypatch, line)
    assert "s3cr3t" not in str(exc.value)
    line = json.dumps({"id": ge._next_id + 1, "error": "拒绝原因"}) + "\n"
    with pytest.raises(GoEngineUnavailable) as exc:
        _call(monkeypatch, line)
    assert "拒绝原因" in str(exc.value)


def test_hello_and_status_judged(monkeypatch):
    line = json.dumps(
        {
            "id": ge._next_id + 1,
            "result": {"protocol": True, "go_version": {"x": 1},
                       "methods": "file.sha256"},
        }
    ) + "\n"
    with pytest.raises(GoEngineUnavailable):
        _call(monkeypatch, line, method="engine.hello")
    line = json.dumps(
        {
            "id": ge._next_id + 1,
            "result": {"protocol": 1, "engine": "go",
                       "go_version": "go1.22", "methods": ["file.sha256", 3]},
        }
    ) + "\n"
    hello, _ = _call(monkeypatch, line, method="engine.hello")
    assert hello["methods"] == ["file.sha256"]
    monkeypatch.setattr(ge, "_hello", {"go_version": {"x": 1},
                                       "methods": "file.sha256"})
    snap = ge.status()
    assert snap["go_version"] is None
    assert snap["methods"] == []


def test_request_shape_judged_before_wire(monkeypatch):
    line = json.dumps({"id": ge._next_id + 1, "result": 1}) + "\n"
    for kwargs in (
        {"method": {"m": 1}},
        {"method": ""},
        {"method": "file.sha256", "params": "path"},
        {"method": "file.sha256", "params": {1: "x"}},
        {"method": "file.sha256", "space": {"s": "secret"}},
        {"method": "file.sha256", "space": ""},
        {"method": "file.sha256", "params": {"v": float("nan")}},
    ):
        fake = _Fake(line)
        monkeypatch.setattr(ge, "_proc", fake)
        with pytest.raises(GoEngineUnavailable):
            ge.call(
                kwargs.get("method", "file.sha256"),
                kwargs.get("params", {}),
                space_id=kwargs.get("space", "system"),
            )
        assert fake.stdin.getvalue() == ""


def test_engine_unavailable_detail_judged():
    with pytest.raises(ValueError):
        EngineUnavailableError({"secret": "x"})
    with pytest.raises(ValueError):
        EngineUnavailableError("原因", install_hint=["a"])
    with pytest.raises(ValueError):
        EngineUnavailableError("")
    with pytest.raises(ValueError):
        EngineUnavailableError("   ")
    err = EngineUnavailableError("没装引擎", install_hint="装包")
    assert err.detail == "没装引擎"
    assert err.install_hint == "装包"
    assert str(err) == "没装引擎"


def test_sha256_result_judged(monkeypatch, tmp_path):
    target = tmp_path / "x.bin"
    target.write_bytes(b"x")
    for result in ({"sha256": {"x": 1}}, "nope", {"sha256": "zz"},
                   {"sha256": "ab" * 10}, None):
        line = json.dumps({"id": ge._next_id + 1, "result": result}) + "\n"
        monkeypatch.setattr(ge, "_proc", _Fake(line))
        with pytest.raises(GoEngineUnavailable):
            sha256_file(target)
    digest = "ab" * 32
    line = json.dumps({"id": ge._next_id + 1,
                       "result": {"sha256": digest}}) + "\n"
    monkeypatch.setattr(ge, "_proc", _Fake(line))
    assert sha256_file(target) == digest
    with pytest.raises(GoEngineUnavailable):
        sha256_file({"path": "x"})
