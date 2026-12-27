"""retry-check-b 20261227: retry residual shapes fail-closed, bounded.

First batch judged Task/EvaluationCriteria/snapshot/gateway retry
counts; retry-sweep judged resilience/provider/adapter. Residual:
retryable flags read via bool() ("false" -> retry forever), ops-lock
retry-after int() crashes / negative / astronomical, tray retry delay
tampered into SetTimer, document read attempts tampered into range(),
chat retry notice container repr riding into state/log, login-throttle
retry-after crashing on stock garbage timestamps.
"""
import os
import threading


def test_model_unavailable_retryable_only_true():
    from src.ai.llm_support import ModelUnavailable
    for v in ("false", "true", 1, 0, {"api_key": "SECRET"}, [1], None):
        assert ModelUnavailable("x", retryable=v).retryable is False, v
    assert ModelUnavailable("x", retryable=True).retryable is True
    e = ModelUnavailable({"api_key": "SECRET"})
    assert "SECRET" not in str(e)
    assert ModelUnavailable("未连模型").args[0] == "未连模型"


def test_model_failure_tampered_no_ride():
    from src.ai.llm_support import ModelUnavailable
    from src.ai.tools_local import _model_failure
    e = ModelUnavailable("未连模型")
    e.retryable = "false"
    e.code = {"api_key": "SECRET"}
    out = _model_failure(e)
    assert out["retryable"] is False
    assert out["code"] == "model_unavailable"
    assert "SECRET" not in repr(out)


def test_ops_lock_retry_after_judged():
    from src.ai.ops_console import OpsLockRateLimited
    for v in ({"a": "SECRET"}, None, float("nan"), float("inf"), "60", True):
        assert OpsLockRateLimited(v).retry_after_seconds == 60, v
    assert OpsLockRateLimited(-5).retry_after_seconds >= 1
    assert OpsLockRateLimited(10**18).retry_after_seconds <= 3600
    assert OpsLockRateLimited(30).retry_after_seconds == 30


def test_tray_retry_delay_judged():
    from src.desktop.tray import SystemTray
    t = SystemTray.__new__(SystemTray)
    t._running = True
    t._hwnd = 123
    t._ready = threading.Event()
    seen = []

    class Gui:
        def SetTimer(self, hwnd, tid, delay, cb):
            seen.append(delay)

    t._w32 = (None, None, Gui())
    for v in ("false", {"a": "SECRET"}, None, float("nan"), -100, 0, 10**18):
        t._retry_delay_ms = v
        t._schedule_icon_retry()
        assert isinstance(seen[-1], int) and 1 <= seen[-1] <= 30000, v
        assert isinstance(t._retry_delay_ms, int)
        assert 1 <= t._retry_delay_ms <= 30000, v
    t._retry_delay_ms = 1000
    t._schedule_icon_retry()
    assert seen[-1] == 1000 and t._retry_delay_ms == 2000


def test_document_read_attempts_judged(tmp_path):
    from src.common.atomic_write import JsonDocumentStoreMixin

    class Store(JsonDocumentStoreMixin):
        VERSION = 1
        _document_key = "items"
        _document_empty_value = dict
        _document_label = "x"
        _document_shape = "{}"

    path = tmp_path / "s.json"
    path.write_text('{"items": {}}', encoding="utf-8")
    s = Store.__new__(Store)
    s.path = str(path)
    for v in ("false", {"a": 1}, None, 0, -1, True, float("nan"), 10**9):
        s._document_read_attempts = v
        assert s._load_document() == {"items": {}}, v


def test_retry_notice_and_throttle_judged():
    from src.common.retry_value import notice_text_or_none
    assert notice_text_or_none({"api_key": "SECRET"}) is None
    assert notice_text_or_none(None) is None
    assert notice_text_or_none("  正在重试  ") == "正在重试"
    assert len(notice_text_or_none("x" * 100000)) <= 512

    from src.gateway.auth import _throttled_error
    for recent in ([float("inf")], [float("nan")], ["x"], [None], []):
        err = _throttled_error("k", recent, 5)
        retry_after = int(err.headers["Retry-After"])
        assert 1 <= retry_after <= 3600, recent
    assert os.environ.get("JARVIS_RETRY_CHECK_B") is None  # no env tricks
