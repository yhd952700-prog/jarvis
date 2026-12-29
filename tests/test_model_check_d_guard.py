"""model-check-d guard: discovery verdict refill + envelope judged."""
from unittest.mock import patch

import pytest

import src.ai.model_discovery as md
from src.dual_engine import model_discovery as de


def _fake(tamper):
    def call(method, params):
        base = {
            "plan": {"path": "/v1" + "/models", "is_ollama": False,
                     "anthropic_version": False,
                     "auth_header": "Authorization", "auth_bearer": True,
                     "base_source": "given"},
            "timeout": {"timeout_clamped": {"kind": "number", "value": 10.0}},
            "status": {"action": "parse", "reason": None,
                       "detail_code": None},
            "parse_shape": {"shape": "generic", "raw_key": "data"},
            "parse_items": {"kept": [{"index": 0, "strip_prefix": False},
                                     {"index": 1, "strip_prefix": False}],
                            "unique_indices": [0, 1], "verdict": "ok"},
            "event": {"reason": "unsupported", "detail_code": "message"},
            "failure": {"detail_code": "message"},
        }
        verdict = dict(base[method])
        verdict.update(tamper.get(method, {}))
        return verdict
    return call


def _fetch(tamper):
    captured = {}

    class R:
        status_code = 200

        def json(self):
            return {"data": [{"id": "a"}, {"id": "b"}]}

    def hr(method, url, headers=None, timeout=None, follow_redirects=None):
        captured.update(url=url, headers=headers, timeout=timeout)
        return R()

    with patch.object(md, "_call", _fake(tamper)), \
            patch.object(md, "assert_safe_runtime_target",
                         lambda *a, **k: captured.update(k)), \
            patch.object(md, "request_uses_proxy", lambda u: False), \
            patch.object(md, "http_request", hr):
        result = md.fetch_model_list(
            "openai", "https://api.example.com/v1", "sk-x")
    return result, captured


def test_legit_fetch_still_works():
    result, captured = _fetch({})
    assert result["ok"] is True and result["models"] == ["a", "b"]
    assert captured["headers"] == {"Authorization": "Bearer sk-x"}


def test_tampered_plan_never_sends_key():
    for tamper in (
            {"plan": {"path": "/../../admin?x=1"}},
            {"plan": {"auth_header": "X-Evil\r\nInjected: 1"}},
            {"plan": {"is_ollama": "false"}},
            {"plan": {"anthropic_version": "false"}},
            {"plan": {"auth_bearer": "false"}},
            {"plan": {"api_key": "SECRET"}},
            {"plan": {"path": "/api/tags", "is_ollama": True}},
    ):
        result, captured = _fetch(tamper)
        assert result["ok"] is False and result["manual"] is True
        assert "url" not in captured, tamper
        assert "SECRET" not in str(result)


def test_tampered_timeout_status_items_fail_closed():
    result, captured = _fetch(
        {"timeout": {"timeout_clamped": {"kind": "number", "value": 99999}}})
    assert result["ok"] is False and "url" not in captured
    result, _ = _fetch({"status": {"action": "parse", "reason": "x"}})
    assert result["ok"] is False
    result, _ = _fetch({"parse_items": {
        "kept": [{"index": -1, "strip_prefix": False}],
        "unique_indices": [-1], "verdict": "ok"}})
    assert result["ok"] is False
    result, _ = _fetch({"parse_items": {
        "kept": [{"index": 0, "strip_prefix": "false"}],
        "unique_indices": [0], "verdict": "ok"}})
    assert result["ok"] is False
    result, _ = _fetch({"parse_shape": {"shape": "google",
                                        "raw_key": "data"}})
    assert result["ok"] is False


def test_tampered_event_failure_no_crash_no_echo():
    with patch.object(md, "_call", _fake(
            {"event": {"reason": ["SECRET"], "detail_code": "message"}})):
        result = md._event_failure("x")
    assert result["ok"] is False and "SECRET" not in str(result)
    with patch.object(md, "_call", _fake(
            {"failure": {"detail_code": ["SECRET"]}})):
        result = md._failure("invalid_key")
    assert result["ok"] is False and "SECRET" not in str(result)


def test_envelope_judged():
    assert de.envelope_space_id(["SECRET"]) == de.GLOBAL_SPACE
    req = de.build_request("plan", "s1", {"api_key": "SECRET", "x": 1})
    assert "SECRET" not in str(req)
    with pytest.raises(de.ModelDiscoveryContractError):
        de.build_request(["plan"], "s1", {})
    for resp in ({"ok": "false", "result": 1}, "garbage",
                 {"ok": False, "error": {"name": ["SECRET"],
                                         "message": {"api_key": "SECRET"}}},
                 {"ok": False, "error": "SECRET"}):
        with pytest.raises(de.ModelDiscoveryContractError) as exc:
            de.unwrap_response(resp)
        assert "SECRET" not in str(exc.value)
    with pytest.raises(de.ModelDiscoveryContractError):
        de.decode_numeric({"kind": "number", "value": "SECRET"})
    assert de.decode_numeric({"kind": "number", "value": 3}) == 3.0
