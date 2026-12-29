"""upgrade-check-e guard 20261227: startup/marker residual shapes fail-closed."""
import json

import pytest

from src.upgrade import dataversion as DV
from src.upgrade import keyformat as KF
from src.upgrade.startup_guard import StartupDataGate, check_startup_data

S = {"api_key": "SECRETVAL"}


def _schema_marker(d, **kw):
    payload = {"schema": "jarvis.data-schema/1", "version": 99,
               "written_by": "9.9", "updated_at": "2026-01-01T00:00:00Z"}
    payload.update(kw)
    (d / "data-schema.json").write_text(json.dumps(payload))


def test_allow_downgrade_only_true_and_gate_judged(tmp_path):
    _schema_marker(tmp_path)
    for bad in ("false", "true", 1, 0, S, ["yes"]):
        gate = check_startup_data(tmp_path, allow_downgrade=bad)
        assert gate.ok is False and gate.action == "blocked"
    assert check_startup_data(tmp_path, allow_downgrade=True).ok is True
    gate = check_startup_data(S)
    assert gate.ok is False and "SECRETVAL" not in gate.message
    with pytest.raises(ValueError):
        StartupDataGate(ok="false", action=S, supported="x", version="99",
                        written_by=S, message=123)
    ok = StartupDataGate(ok=True, action="ok", supported=2, version=1,
                         written_by="1.0", message="")
    assert ok.to_dict()["ok"] is True


def test_data_schema_marker_dup_bounded_neutral(tmp_path):
    (tmp_path / "data-schema.json").write_text(
        '{"schema":"jarvis.data-schema/1","version":99,"version":1,'
        '"written_by":"x","updated_at":"y"}')
    with pytest.raises(DV.DataSchemaError):
        DV.read_data_schema(tmp_path)
    _schema_marker(tmp_path, written_by="x" * 100000 + "\n[FAKE] ok")
    with pytest.raises(DV.DataSchemaError) as ei:
        DV.read_data_schema(tmp_path)
    assert len(str(ei.value)) < 500
    _schema_marker(tmp_path, schema=S)
    with pytest.raises(DV.DataSchemaError) as ei:
        DV.read_data_schema(tmp_path)
    assert "SECRETVAL" not in str(ei.value)
    _schema_marker(tmp_path, version=S)
    with pytest.raises(DV.DataSchemaError) as ei:
        DV.read_data_schema(tmp_path)
    assert "SECRETVAL" not in str(ei.value)
    # symlink marker and oversized marker are unreadable, never followed
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps(
        {"schema": "jarvis.data-schema/1", "version": 1,
         "written_by": "x", "updated_at": "y"}))
    (tmp_path / "data-schema.json").unlink()
    (tmp_path / "data-schema.json").symlink_to(outside)
    with pytest.raises(DV.DataSchemaError):
        DV.read_data_schema(tmp_path)
    (tmp_path / "data-schema.json").unlink()
    (tmp_path / "data-schema.json").write_bytes(b" " * 200000)
    with pytest.raises(DV.DataSchemaError):
        DV.read_data_schema(tmp_path)
    with pytest.raises(DV.DataSchemaError) as ei:
        DV.stamp_data_schema(tmp_path, app_version=S)
    assert "SECRETVAL" not in str(ei.value)
    with pytest.raises(ValueError):
        DV.DataSchemaState(schema="jarvis.data-schema/1", version=1,
                           written_by="x" * 100000, updated_at="y")


def test_key_format_marker_dup_and_min_floor(tmp_path):
    (tmp_path / "data-format.json").write_text(
        '{"schema":"jarvis.data-format/1","integrity_key":"plaintext-v0",'
        '"integrity_key":"wrapped-v1","min_version":"banana",'
        '"written_by":{"api_key":"SECRETVAL"}}')
    with pytest.raises(KF.KeyFormatError) as ei:
        KF.read_key_format_marker_strict(tmp_path)
    assert "SECRETVAL" not in str(ei.value)
    assert KF.read_key_format_marker(tmp_path) is None
    # wrapped marker with garbage/tampered-low min_version floors at 0.1.2
    for bad_min in ("banana", "0.0.1", S, None, ""):
        (tmp_path / "data-format.json").write_text(json.dumps(
            {"schema": "jarvis.data-format/1",
             "integrity_key": "wrapped-v1", "min_version": bad_min,
             "written_by": S}))
        assert KF.required_min_build(tmp_path) == KF.KEY_FORMAT_MIN_BUILD
        msg = KF.check_startup_key_format(tmp_path, "0.1.1")
        assert msg is not None and "SECRETVAL" not in msg
        # garbage app version never fails open when a minimum exists
        msg = KF.check_startup_key_format(tmp_path, S)
        assert msg is not None and "SECRETVAL" not in msg
        assert KF.check_startup_key_format(tmp_path, "999.0.0") is None
    (tmp_path / "data-format.json").write_text(json.dumps(
        {"schema": S, "integrity_key": "wrapped-v1"}))
    with pytest.raises(KF.KeyFormatError) as ei:
        KF.read_key_format_marker_strict(tmp_path)
    assert "SECRETVAL" not in str(ei.value)


def test_key_format_report_and_stamp_judged(tmp_path):
    for bad in ("x", None, {"key_format": "wrapped-v1", "rows_signed": S},
                {"key_format": "wrapped-v1", "rows_signed": "false"},
                {"key_format": "wrapped-v1", "rows_signed": -5},
                {"key_format": "wrapped-v1", "rows_signed": True}):
        assert KF.key_format_needs_downgrade(bad, "0.1.1") is False
    assert KF.key_format_needs_downgrade(
        {"key_format": "wrapped-v1", "rows_signed": 3}, "0.1.1") is True
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "integrity.key").write_text("plainkey123")
    assert KF.stamp_key_format(tmp_path, S) is None
    marker = KF.stamp_key_format(tmp_path, "1.2.3")
    assert marker["written_by"] == "1.2.3"
    # huge key file: detection reads head only, still classifies
    (cfg / "integrity.key").write_bytes(b"JARVIS-RAW-1:" + b"x" * 5000000)
    assert KF.detect_key_format(tmp_path) == KF.KEY_FORMAT_WRAPPED
    assert KF.detect_key_format(S) == "unreadable"


def test_legit_markers_still_work(tmp_path):
    _schema_marker(tmp_path, version=1)
    state = DV.read_data_schema(tmp_path)
    assert state.version == 1 and state.written_by == "9.9"
    gate = check_startup_data(tmp_path)
    assert gate.ok is True and gate.action == "ok"
    (tmp_path / "data-format.json").write_text(json.dumps(
        {"schema": "jarvis.data-format/1",
         "integrity_key": "wrapped-v1", "min_version": "0.5.0",
         "written_by": "0.5.0", "updated_at": "2026-01-01T00:00:00Z", "extra": S}))
    marker = KF.read_key_format_marker(tmp_path)
    assert marker["min_version"] == "0.5.0" and "extra" not in marker
    assert KF.required_min_build(tmp_path) == "0.5.0"
