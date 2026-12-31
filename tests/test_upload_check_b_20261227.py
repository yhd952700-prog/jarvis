"""upload-check-b 20261227: upload dual adapters + verdict refill.

Probe-proven: container space repr (secret) into IPC envelope,
unhashable method crash, unknown method echo, bare-string params
crash, secret params ride, non-mapping response/error crash,
container error repr echo, transport/sidecar exception raw echo,
non-mapping sidecar outcome crash -- in all three upload
adapters (resumable/scan/multipart). Verdict refill unjudged:
garbage resumable action created a session / negative offset
committed; tampered scan verdict ok="false" read ok=True with
char-split findings; multipart raise source unhashable crashed
and garbage check echoed. Garbage fails closed neutral.
"""
import hashlib
import sys
import types

try:
    import importlib

    importlib.import_module("requests_toolbelt")
except ImportError:
    _m = types.ModuleType("requests_toolbelt")
    _m.MultipartEncoder = object
    sys.modules["requests_toolbelt"] = _m

import pytest

from src.dual_engine import (
    multipart_form_judgement as M,
    resumable_upload_judgement as R,
    upload_scan_judgement as S,
)

SECRET = {"api_key": "SECRET123"}
ADAPTERS = [
    (R, "resumable_upload", "ResumableUploadCoreError",
     R.ResumableUploadContractError, R.ResumableUploadRefusalError,
     R.ResumableUploadClient),
    (S, "scan", "UploadScanCoreError",
     S.UploadScanContractError, S.UploadScanRefusalError,
     S.UploadScanClient),
    (M, "multipart_form_judgement", "MultipartFormCoreError",
     M.MultipartFormContractError, M.MultipartFormRefusalError,
     M.MultipartFormClient),
]


def test_envelope_and_build_judged():
    for mod, method, _core, err, _ref, _client in ADAPTERS:
        assert mod.envelope_space_id(SECRET) == "global_legacy"
        assert mod.envelope_space_id("x" * 100000) == "global_legacy"
        assert mod.envelope_space_id("s1") == "s1"
        with pytest.raises(err):
            mod.build_request(["unhashable"], "s1", {})
        with pytest.raises(err) as ei:
            mod.build_request("evilSECRET", "s1", {})
        assert "evilSECRET" not in str(ei.value)
        with pytest.raises(err):
            mod.build_request(method, "s1", "bare")
        req = mod.build_request(
            method, "s1", {"api_key": "SECRET123", "phase": "create"})
        assert "SECRET123" not in str(req)
        assert req["params"] == {"phase": "create"}
        with pytest.raises(Exception) as ei:
            mod.build_request(method, SECRET, {})
        assert "SECRET123" not in str(ei.value)


def test_unwrap_judged():
    for mod, _m, core, err, ref, _c in ADAPTERS:
        with pytest.raises(err):
            mod.unwrap_response("junk")
        with pytest.raises(err) as ei:
            mod.unwrap_response({"ok": False, "error": {
                "name": SECRET, "message": SECRET}})
        assert "SECRET123" not in str(ei.value)
        with pytest.raises(ref) as ei:
            mod.unwrap_response({"ok": False, "error": {
                "name": core, "message": "no", "reason": "bad",
                "params": {"api_key": "SECRET123", "sheet": 1}}})
        assert "SECRET123" not in str(ei.value.params)
        assert mod.unwrap_response(
            {"ok": True, "result": {"action": "ok"}}) == {"action": "ok"}


def test_client_sidecar_no_echo_no_crash():
    for mod, method, _core, _err, _ref, client in ADAPTERS:
        def boom(req):
            raise RuntimeError("SECRET123 boom")
        with pytest.raises(Exception) as ei:
            client(boom).call(method, "s1", {})
        assert "SECRET123" not in str(ei.value)

        class Junk:
            def call(self, *a, **k):
                return "junk"
        with pytest.raises(Exception) as ei:
            mod.sidecar_transport(Junk())(
                {"method": method, "space_id": "s1", "params": {}})
        assert not isinstance(ei.value, TypeError)

        class Boom:
            def call(self, *a, **k):
                raise RuntimeError("SECRET123 sidecar")
        with pytest.raises(Exception) as ei:
            mod.sidecar_transport(Boom())(
                {"method": method, "space_id": "s1", "params": {}})
        assert "SECRET123" not in str(ei.value)


def test_resumable_verdict_garbage_fails_closed(monkeypatch):
    import src.common.resumable_upload as RU

    monkeypatch.setattr(R, "judge",
                        lambda m, env, params: {"action": "whatever"})
    led = RU.UploadLedger()
    with pytest.raises(Exception):
        led.create(space_id="", total_bytes=-5, filename="../evil")
    assert led._sessions == {}

    led._sessions["s"] = {
        "space_id": "sp", "total": 10, "offset": 0, "filename": "f",
        "hasher": hashlib.sha256(), "complete": False}
    monkeypatch.setattr(
        R, "judge",
        lambda m, env, params: {"action": "append_ok"}
        if params["phase"] == "append"
        else {"action": "append_commit", "new_offset_text": "-999"})
    with pytest.raises(Exception):
        led.append("s", space_id="sp", offset=0, chunk=b"abc")
    assert led._sessions["s"]["offset"] == 0

    monkeypatch.setattr(R, "judge",
                        lambda m, env, params: {"action": "junk"})
    with pytest.raises(Exception):
        led.complete("s", space_id="sp")
    assert led._sessions["s"]["complete"] is False


def test_scan_verdict_tamper_never_ok(monkeypatch):
    import src.security.upload_scan as US

    seq = iter([
        {"findings": "eicar", "run_clamav": "false"},
        {"append": None, "scanner": SECRET, "ok": "false"}])
    monkeypatch.setattr(S, "judge",
                        lambda m, env, params: next(seq))
    with pytest.raises(Exception):
        US.scan_bytes(b"hello")

    seq = iter([
        {"findings": [], "run_clamav": True},
        {"append": None, "scanner": "builtin-archive", "ok": "false"}])
    monkeypatch.setattr(S, "judge",
                        lambda m, env, params: next(seq))
    with pytest.raises(Exception):
        US.scan_bytes(b"hello")


def test_multipart_verdict_garbage_neutral(monkeypatch):
    import src.common.multipart_form as MF

    monkeypatch.setattr(
        M, "judge",
        lambda method, facts: {"action": "raise",
                               "source": ["unhashable"]})
    with pytest.raises(Exception) as ei:
        MF.encode_multipart_form([MF.MultipartField("a", "b")])
    assert not isinstance(ei.value, (TypeError, KeyError))

    monkeypatch.setattr(
        M, "judge",
        lambda method, facts: {"action": "ok"}
        if facts["phase"] == "form_gate"
        else {"action": "refuse", "check": SECRET})
    with pytest.raises(ValueError) as ei:
        MF.encode_multipart_form([MF.MultipartField("a", "b")])
    assert "SECRET123" not in str(ei.value)
