"""compat-check-b guards: rename shadow, tamper, fail-open residuals.

Probe evidence (2026-12-28): shadow rename spellings invisible to
resolve/get_env and old-key lookup never fell forward; legacy
LIUHAO_ALLOW_DATA_DOWNGRADE unread; a file posed as data dir;
tampered finding level hid REFUSE blockers; empty report read
DIRECT; bogus backup authorized marker deletion; legacy/shadow
app.env secret keys read DIRECT and bad UTF-8 crashed the gate;
audit DB under a '?' path counted 0; downgrade plain newline
injected env lines; marker updated_at garbage/future accepted;
gate evil action/tamper rode to_dict; matrix min_version garbage
and markdown link injection.
"""
from __future__ import annotations

import json
import sqlite3

import pytest

from src.common import env_compat as E
from src.upgrade import compat as C
from src.upgrade import compat_matrix as M
from src.upgrade import dataversion as DV
from src.upgrade import startup_guard as SG

SECRET = "sk-" + "a" * 30


def test_rename_shadow_and_counterpart_lookup(monkeypatch):
    assert E.resolve_config_key({"jarvis.foo": 1}, "liuhao.foo") == 1
    assert E.resolve_config_key({"liuhao.foo": 2}, "jarvis.foo") == 2
    assert E.resolve_config_key({"Jarvis.foo": 3}, "jarvis.foo") == 3
    assert E.resolve_config_key({"ｊａｒｖｉｓ.foo": 4}, "jarvis.foo") == 4
    assert E.legacy_config_key("Jarvis.foo") == "liuhao.foo"
    assert E.legacy_env_name("jarvis_foo") == "LIUHAO_foo"
    assert E.new_env_name("liuhao_foo") == "JARVIS_foo"
    with pytest.raises(ValueError):
        E.legacy_env_name("JARVIS_")
    monkeypatch.delenv("JARVIS_FOO", raising=False)
    monkeypatch.setenv("LIUHAO_FOO", "old")
    assert E.get_env("jarvis_FOO") == "old"
    monkeypatch.delenv("JARVIS_ALLOW_DATA_DOWNGRADE", raising=False)
    monkeypatch.setenv("LIUHAO_ALLOW_DATA_DOWNGRADE", "1")
    assert SG.allow_downgrade_requested() is True


def test_dir_file_and_home_parts(tmp_path):
    f = tmp_path / "afile"
    f.write_text("x")
    d = tmp_path / "dir"
    d.mkdir()
    assert E.new_or_legacy_dir(f, d) == d.resolve()
    with pytest.raises(ValueError):
        E.new_or_legacy_dir(f, f)
    with pytest.raises(ValueError):
        E.app_data_dir(f)
    for bad in ("a:b", "CON", "foo.", "foo ", "(null)"):
        with pytest.raises(ValueError):
            E.legacy_home_subdir(bad)


def test_finding_report_tamper_and_empty():
    with pytest.raises(ValueError):
        C.CompatReport("0.1.0", 1, [])
    with pytest.raises(ValueError):
        C.CompatReport("0.1.0", 0, [C.CompatFinding("c", "t", "direct", "d")])
    with pytest.raises(ValueError):
        C.CompatFinding("c", "t", "downgrade", "d", action="rm_rf")
    with pytest.raises(ValueError):
        C.CompatFinding("c", "t", "direct", SECRET)
    report = C.CompatReport(
        "0.1.0", 1, [C.CompatFinding("c", "t", "refuse", "d")])
    report.findings[0].level = "refuse"
    assert report.level is C.CompatLevel.REFUSE
    assert len(report.blockers) == 1
    assert report.to_dict()["level"] == "refuse"
    report.findings[0].data = {"api_key": SECRET}
    assert SECRET not in json.dumps(report.to_dict())


def test_assess_bogus_backup_and_missing_dir(tmp_path):
    (tmp_path / "data-schema.json").write_text(json.dumps(
        {"schema": "jarvis.data-schema/1", "version": 99,
         "written_by": "9.9", "updated_at": "2026-01-01T00:00:00Z"}))
    report = C.assess_rollback(
        tmp_path, target_version="0.1.0", backup_dir=tmp_path / "nope")
    assert report.level is C.CompatLevel.REFUSE
    with pytest.raises(ValueError):
        C.assess_rollback(tmp_path / "missing", target_version="0.1.0")


def test_app_env_legacy_shadow_and_bad_utf8(tmp_path):
    (tmp_path / "config").mkdir()
    env = tmp_path / "config" / "app.env"
    for line in (b"LIUHAO_JWT_SECRET=JARVIS-DPAPI-1:xyz\n",
                 b"jarvis_jwt_secret=JARVIS-DPAPI-1:xyz\n"):
        env.write_bytes(line)
        assert C._check_app_env(tmp_path, "0.1.0").level is \
            C.CompatLevel.DOWNGRADE
        assert C.required_min_build_all(tmp_path) is not None
    env.write_bytes(b"JARVIS_JWT_SECRET=\xff\xfe\n")
    assert C._check_app_env(tmp_path, "0.1.0").level is C.CompatLevel.REFUSE
    assert C.required_min_build_all(tmp_path) is not None
    assert C.check_startup_compat(tmp_path, "0.1.0") is not None


def test_audit_question_path_and_vector_meta(tmp_path):
    q = tmp_path / "a?b"
    q.mkdir()
    conn = sqlite3.connect(q / "audit_store.db")
    conn.execute("create table audit_events (hash_alg text)")
    conn.execute("insert into audit_events values ('hmac-sha256')")
    conn.commit()
    conn.close()
    assert C._check_audit_chain(q, None).data["keyed"] == 1
    assert C.required_min_build_all(q) is not None
    (tmp_path / "data").mkdir()
    conn = sqlite3.connect(tmp_path / "data" / "knowledge_vectors.sqlite3")
    conn.execute("create table knowledge_vectors (id int)")
    conn.execute("insert into knowledge_vectors values (1)")
    conn.execute("create table knowledge_index_meta (key text, value text)")
    conn.execute("insert into knowledge_index_meta values "
                 "('embedding_dim', 'abc')")
    conn.commit()
    conn.close()
    finding = C._check_vector_index(tmp_path)
    assert finding.level is C.CompatLevel.REFUSE or finding.degraded
    assert "abc" not in finding.detail


def test_downgrade_plain_newline_refused(tmp_path, monkeypatch):
    (tmp_path / "config").mkdir()
    env = tmp_path / "config" / "app.env"
    env.write_text("JARVIS_JWT_SECRET=JARVIS-DPAPI-1:xyz\n")
    monkeypatch.setattr(C, "is_machine_bound_payload", lambda v: True)
    monkeypatch.setattr(
        C, "unwrap_machine_bound",
        lambda v, purpose=None: (b"plain\nJARVIS_ALLOW_DATA_DOWNGRADE=1", "x"))
    with pytest.raises(C.DataCompatError):
        C._downgrade_app_env(tmp_path)
    assert "ALLOW" not in env.read_text()


def test_marker_timestamp_and_path(tmp_path):
    (tmp_path / "data-schema.json").write_text(json.dumps(
        {"schema": "jarvis.data-schema/1", "version": 2,
         "written_by": "0.2", "updated_at": "9999-99-99"}))
    with pytest.raises(DV.DataSchemaError):
        DV.read_data_schema(tmp_path)
    with pytest.raises(DV.DataSchemaError):
        DV.marker_path(["x"])


def test_gate_evil_tamper_and_matrix():
    class Evil(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return hash("ok")

    with pytest.raises(ValueError):
        SG.StartupDataGate(True, Evil("blocked"), 2)
    with pytest.raises(ValueError):
        SG.StartupDataGate(True, "blocked", 2)
    gate = SG.StartupDataGate(True, "ok", 2)
    object.__setattr__(gate, "ok", "false")
    with pytest.raises(ValueError):
        gate.to_dict()
    with pytest.raises(ValueError):
        M.CompatRow("db", "c", "verified", "not-a-version", "n", "e")
    row = M.CompatRow("db", "[click](javascript:alert(1))", "verified",
                      "1.0", "n", "e")
    from src.common.compat_value import markdown_cell
    assert "[click](" not in markdown_cell(row.component)
