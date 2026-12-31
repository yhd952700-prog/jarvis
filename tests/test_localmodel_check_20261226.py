"""localmodel-check 20261226 守卫：本地模型裁定形状判定。

登记 docs/LOCALMODEL-CHECK-20261226.md。离线 mock TS 裁定，
不装 llama_cpp、不连 Ollama。
"""
import pytest

import src.ai.local_model as lm


def _harness(monkeypatch, verdict):
    monkeypatch.setattr(lm, "_local_model_call", lambda m, f: verdict)
    return lm.LocalModelHarness()


def test_false_string_ready_not_ready(monkeypatch):
    h = _harness(monkeypatch, {
        "ready": "false", "status_tier": "available", "pick": "ollama",
        "backends": [{"backend": "ollama", "tier": "available",
                      "available": "false", "model_source": "configured",
                      "detail_kind": "ollama_probe_message"}]})
    status = h.status()
    assert status["offline_ready"] is False
    assert status["has_real_backend"] is False
    assert status["backends"][0]["available"] is False


def test_garbage_rows_do_not_crash(monkeypatch):
    h = _harness(monkeypatch, {
        "ready": True, "status_tier": "banana", "pick": "banana",
        "backends": [{"backend": "x"}, "junk", None,
                     {"backend": "stub", "tier": "test_double",
                      "available": True, "model_source": "stub_echo",
                      "detail_kind": "stub_detail"}]})
    rows = h.available_backends()
    assert [r["backend"] for r in rows] == ["stub"]
    assert h.status()["tier"] == "engine_missing"


def test_garbage_chosen_refused_not_llama(monkeypatch):
    h = _harness(monkeypatch, {
        "needs_pick": False, "error_code": None, "chosen": "banana"})
    with pytest.raises(lm.LocalModelError) as exc:
        h.generate("hi", backend="banana")
    assert exc.value.code == "unknown_backend"


def test_garbage_error_code_fail_closed(monkeypatch):
    h = _harness(monkeypatch, {
        "needs_pick": "false", "error_code": "banana", "chosen": "stub"})
    with pytest.raises(lm.LocalModelError):
        h.generate("hi")


def test_probe_models_shape_cleaned(monkeypatch):
    from src.common import localmodel_value as lv
    assert lv.probe_first_model("qwen") is None
    assert lv.probe_first_model([{"x": 1}]) is None
    assert lv.probe_first_model([" qwen2.5:3b "]) == "qwen2.5:3b"
    assert lv.probe_first_model(["a" * 500]) is None


def test_verdict_pick_whitelist():
    from src.common import localmodel_value as lv
    verdict = lv.assess_verdict({"ready": True, "status_tier": "available",
                                 "pick": "stub", "backends": []})
    assert verdict["pick"] is None
    assert verdict["ready"] is False
