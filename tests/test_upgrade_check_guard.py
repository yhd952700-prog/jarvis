"""upgrade-check guard 20261226: false flags/shape garbage refused."""
import pytest

from src.upgrade.models import (
    ApplyResult, CheckResult, CheckStatus, DataGuardReport, DownloadResult,
    ReleaseInfo,
)
from src.upgrade.update_check import _notify_result_dicts, update_check_interval_seconds

SHA = "a" * 64

def release(**kw):
    base = dict(version="2.0.3", artifact="jarvis.zip", sha256=SHA)
    base.update(kw); return ReleaseInfo(**base)

def test_release_shape_judged():
    assert release(sha256=SHA.upper()).sha256 == SHA
    # sha/size/signature 垃圾下载层拒绝，to_dict 不骑行不假报有签名
    bad = release(sha256="zz", size=True, signature=["s"],
                  signature_algorithm=["ed25519"])
    assert bad.to_dict()["sha256"] == "" and bad.to_dict()["size"] is None
    assert bad.to_dict()["signature"] is False
    assert bad.to_dict()["signature_algorithm"] is None
    for kw in (dict(version=["2"]), dict(artifact={"a":1}),
               dict(channel="banana"),
               dict(channel=""), dict(files=[1]), dict(files="x"),
               dict(data_schema_version="x"), dict(data_schema_version=-1),
               dict(notes=["n"])):
        with pytest.raises(ValueError):
            release(**kw)

def test_check_result_shape():
    c = CheckResult(status="up_to_date", message="ok", offline="false")
    assert c.status is CheckStatus.UP_TO_DATE and c.offline is False
    assert c.to_dict()["offline"] is False
    for kw in (dict(status="banana"), dict(status=["x"]), dict(message=["m"]),
               dict(channel="banana"), dict(release={"x":1}),
               dict(current_version=["1"])):
        with pytest.raises(ValueError):
            CheckResult(**{"status": CheckStatus.UP_TO_DATE, "message": "m", **kw})

def test_download_false_signature_not_verified():
    d = DownloadResult(path="p", sha256=SHA, size=1, release=release(),
                       signature_verified="false", signature_note="n",
                       temporary="false")
    assert d.signature_verified is False and d.temporary is False
    assert d.to_dict()["signature_verified"] is False
    for kw in (dict(path=["p"]), dict(sha256="zz"), dict(size=-1),
               dict(size=True), dict(release={"x":1}), dict(signature_note=["n"])):
        with pytest.raises(ValueError):
            DownloadResult(**{"path":"p","sha256":SHA,"size":1,"release":release(),
                              "signature_verified":True,"signature_note":"n",**kw})

def test_apply_and_guard_flags():
    a = ApplyResult(record_id="r", backup_id="b", from_version="1",
                    to_version="2", installed_files=1, data_checked_files=0,
                    self_check_passed="false")
    assert a.self_check_passed is False
    for kw in (dict(installed_files=-3), dict(data_checked_files=True),
               dict(record_id=["r"]), dict(pruned_files="abc"),
               dict(pruned_files=(["x"],)), dict(self_check_issues=-1)):
        with pytest.raises(ValueError):
            ApplyResult(**{"record_id":"r","backup_id":"b","from_version":"1",
                           "to_version":"2","installed_files":1,
                           "data_checked_files":0,**kw})
    g = DataGuardReport(ok="false", files_checked=1)
    assert g.ok is False
    for kw in (dict(files_checked=-1), dict(issues=[{"x":1}]),
               dict(issues="x")):
        with pytest.raises(ValueError):
            DataGuardReport(**{"ok":True,**kw})

def test_interval_finite_capped(monkeypatch):
    for raw in ("nan", "inf", "-inf", "1e30", "59", "x", ""):
        monkeypatch.setenv("JARVIS_UPDATE_CHECK_INTERVAL", raw)
        if raw == "":
            assert update_check_interval_seconds() == 7*24*3600
        else:
            with pytest.raises(ValueError):
                update_check_interval_seconds()
    monkeypatch.setenv("JARVIS_UPDATE_CHECK_INTERVAL", "3600")
    assert update_check_interval_seconds() == 3600.0

def test_notify_ok_only_true():
    rows = _notify_result_dicts([
        {"ok": "false", "channel": ["x"], "detail": {"a": 1}},
        type("R", (), {"ok": "false", "channel": "tray", "detail": "d"})(),
        {"ok": True, "channel": "tray", "detail": "ok"},
        "garbage", None,
    ])
    assert [r["ok"] for r in rows] == [False, False, True, False, False]
    assert all(isinstance(r["channel"], str) for r in rows)
    assert not any(r["ok"] for r in rows[:2])
