"""diagnostics-check 20261227 guard: residual diagnostics shapes.

Probe-proven defects (temp dirs only): log symlink escape into
both bundles + whole-file tail read, URL credential/query
retention + container/bad-port crash, bare-string port split +
garbage port crash/repr probe, gateway payload garbage crash /
``ok="false"`` fake pass / container secret riding, bundle
filename traversal, blocked/omitted garbage crash, SBOM/about
shape garbage + ``is_root="false"`` path disclosure.
"""
from __future__ import annotations

import pytest

from src.desktop import diagnostics as dd
from src.gateway import diagnostic_bundle as gb

SECRET = "sk-live-SECRETXYZ123456"


def test_log_symlink_escape_and_bounded_tail(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("OUTSIDE-LINE\n", encoding="utf-8")
    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "evil.log").symlink_to(outside)
    (logs / "real.log").write_text("real-line\n", encoding="utf-8")
    for collected in (gb._collect_logs(logs), dd._collect_logs(logs)):
        joined = "\n".join(collected.values())
        assert "OUTSIDE-LINE" not in joined
        assert "real-line" in joined
    # tail reads only the tail window, never the whole file
    big = logs / "big.log"
    big.write_bytes(b"log line padding text\n" * 100_000 + b"TAIL-END\n")
    assert "TAIL-END" in gb._tail_log(big)
    assert "TAIL-END" in dd._tail_log(big)


def test_sanitize_url_and_ports_shapes():
    assert dd._sanitize_url(["http://x"]) is None
    assert dd._sanitize_url(f"http://user:{SECRET}@127.0.0.1:8080/cb?api_key={SECRET}#access_token={SECRET}") \
        == "http://127.0.0.1:8080/cb"
    assert dd._sanitize_url("http://user:pass@host:99999/p") is None
    assert dd._sanitize_url("javascript:alert(1)") is None
    assert dd._sanitize_url(None) is None
    assert dd._sanitize_url("http://127.0.0.1:11434") == "http://127.0.0.1:11434"
    ports = dd._collect_ports("8080")
    assert ports["checked"] == [] and ports["entries"] == []
    ports = dd._collect_ports([["x"], 99999, True, "8080", 18080, 18080])
    assert ports["checked"] == [18080]
    probe = dd._collect_ready_probe([["x"], "8080"])
    assert all("[" not in p["url"] for p in probe["probes"])
    evil = type("E", (), {"__str__": lambda s: "disk_space_low"})()
    assert dd._check_priority(evil) == len(dd._CHECK_ORDER)
    assert dd._check_priority("disk_space_low") == 0


def test_gateway_payload_shapes(monkeypatch):
    assert gb._safe_mapping(["status"], ("status",)) == {}
    assert gb._safe_mapping({"s": 1}, "s") == {}
    cleaned = gb._safe_mapping(
        {"status": ["x"], "mode": SECRET, "simulated": "false",
         "count": True, "ok": "false"},
        ("status", "mode", "simulated", "count", "ok"),
        bool_fields=("simulated", "ok"), int_fields=("count",))
    assert cleaned == {"status": None, "mode": None,
                       "simulated": False, "count": 0, "ok": False}

    class Report:
        def to_dict(self):
            return {"ok": "false", "critical_count": ["x"],
                    "warning_count": -3,
                    "findings": [{"code": "A", "severity": "high",
                                  "user_message": SECRET}] * 3
                    + ["junk"] * 5000}
    monkeypatch.setattr(
        "src.observability.production.validate_production_config",
        lambda: Report())
    payload = gb._selfcheck_payload()
    assert payload["ok"] is False
    assert payload["critical_count"] == 0
    assert payload["warning_count"] == 0
    assert len(payload["findings"]) <= 100
    assert SECRET not in repr(payload)


def test_bundle_filename_and_blocked_shapes():
    name = gb.bundle_filename(
        type("E", (), {"strftime": lambda s, f: "../../etc/passwd"})())
    assert "/" not in name and name.endswith(".zip")
    assert "/" not in gb.bundle_filename("2026")
    blocked = gb.DiagnosticBundleBlocked(
        "m", member=["x"], hits={"a": "x", SECRET: 2, "b": 3},
        omitted=["junk", {"name": SECRET, "hits": {"a": "x"},
                           "total": 999}])
    assert blocked.member == "全部成员"
    assert blocked.total == 3
    assert SECRET not in repr(blocked.hits)
    assert SECRET not in repr(blocked.omitted)
    build = gb.BundleBuild(b"x", ({"hits": {}}, {"name": "a.txt"}))
    assert build.omitted_names == ("a.txt",)


def test_about_root_and_sbom_shapes(monkeypatch, tmp_path):
    # is_root false-string must not disclose absolute paths
    class Ctx:
        is_root = "false"
    payload = gb.about(context=Ctx())
    assert payload["app_dir"] == "<程序目录>"
    assert payload["data_dir"] == "<数据目录>"

    sbom = tmp_path / "sbom-cyclonedx.json"
    sbom.write_text('{"specVersion": ["x"], "metadata": ["x"],'
                    ' "components": "abcde"}', encoding="utf-8")
    monkeypatch.setattr(gb, "REPO_ROOT", tmp_path)
    summary = gb._sbom_summary()
    assert summary["component_count"] == 0
    assert summary["spec_version"] is None
    assert summary["parse_error"] is None

    sbom.write_text('{"specVersion": "1.5", "metadata":'
                    ' {"timestamp": "2026-01-01", "component":'
                    ' {"version": "2.0"}}, "components": [{}, {}]}',
                    encoding="utf-8")
    summary = gb._sbom_summary()
    assert summary["component_count"] == 2
    assert summary["spec_version"] == "1.5"
    assert summary["product_version"] == "2.0"


def test_create_bundle_garbage_inputs(tmp_path):
    with pytest.raises(ValueError):
        dd.create_bundle(out_path=["x"], probe_network=False)
    with pytest.raises(ValueError):
        dd.create_bundle(out_path=tmp_path / "x.zip",
                         ports="8080", probe_network=False)
    with pytest.raises(ValueError):
        dd.create_bundle(out_path=tmp_path / "x.zip",
                         probe_network="false")
    with pytest.raises(ValueError):
        gb.build_bundle(root=["x"])
    with pytest.raises(ValueError):
        gb.build_bundle(log_dir=["x"])
