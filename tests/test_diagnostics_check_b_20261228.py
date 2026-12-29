"""diagnostics-check-b 20261228 guard: residual new shapes.

Probe-proven (temp dirs only): labelled/space-token/bidi text
rode judged_text into model/env/about faces, namespace/labelled
member segments rode judged_member_name, URL path labelled
segments and empty-label hosts rode sanitize_url, shadow
duplicate keys posed as a second dataset in safe_mapping /
hits / omitted rows, garbage prefixes ate the scan caps hiding
true ports/hits/omitted/checks/findings, and a hardlinked log
escaped containment into both bundles.
"""
from __future__ import annotations

import os

from src.common import diagnostics_value as dv
from src.desktop import diagnostics as dd
from src.gateway import diagnostic_bundle as gb


def test_labelled_space_token_bidi_text_refused():
    for bad in ("my pin is 1234", "teacher account:alice",
                "team nu11", "credit score750", "信用分750",
                "magiclinkabc123xyz", "bank_account-123456",
                "alice\u202ebob", "alice\u200bbob"):
        assert dv.judged_text(bad) is None, bad
        assert dv.clean_scalar(bad) is None, bad
    for good in ("bank account explained", "token count 5",
                 "password manager notes", "Alice Smith",
                 "llama3:8b", "café", "2.0"):
        assert dv.judged_text(good) == good, good
    assert dv.clean_scalar(-0.0) == 0.0
    assert str(dv.clean_scalar(-0.0)) == "0.0"


def test_member_and_url_segments_refused():
    for bad in ("tenant/alice.txt", "account/alice.txt",
                "nu11.txt", "magiclinkabc123.txt",
                "global_legacy.txt", "docs/./a.txt",
                "a//b.txt", "docs/", "team nu11.txt"):
        assert dv.judged_member_name(bad) is None, bad
    for good in ("docs/guide.txt", "password-manager.txt",
                 "summary.json", "logs/error.log.txt"):
        assert dv.judged_member_name(good) == good, good
    for bad_url in ("http://127.0.0.1/my pin is 1234",
                    "http://127.0.0.1/account:alice",
                    "http://127.0.0.1/tenant/alice",
                    "http://127.0.0.1/%74eacher%20account%3Aalice",
                    "http://example.com../p",
                    "http://127.0.0.1\\@evil.com/p"):
        assert dv.sanitize_url(bad_url) is None, bad_url
    assert dv.sanitize_url("http://127.0.0.1:11434/v1") \
        == "http://127.0.0.1:11434/v1"
    assert dv.sanitize_url("http://example.com./p") \
        == "http://example.com./p"


def test_shadow_duplicates_fail_closed():
    cleaned = dv.safe_mapping(
        {"ok": True, "0k": False}, ("ok",), bool_fields=("ok",))
    assert cleaned == {"ok": False}
    cleaned = dv.safe_mapping(
        {"status": "good", "Status": "bad"}, ("status",))
    assert cleaned == {"status": None}
    cleaned = dv.safe_mapping(
        {"status": "good", "Status": "good"}, ("status",))
    assert cleaned == {"status": "good"}
    assert dv.clean_hits({"author": 1, "4uthor": 2}) == {"author": 1}
    assert dv.clean_hits({"my pin is 1234": 3}) == {}
    rows = dv.clean_omitted([
        {"name": "a.txt", "Name": "b.txt", "hits": {"a": 1}},
        {"name": "a.txt", "hits": {"a": 1}},
        {"name": "a.txt", "hits": {"a": 2}},
    ])
    assert rows == ({"name": "a.txt", "hits": {"a": 1}, "total": 1},)


def test_garbage_prefix_does_not_hide_true_rows(monkeypatch):
    assert dv.judged_ports(["x"] * 256 + [18080]) == [18080]
    hits = {f"g{i}": 0 for i in range(64)}
    hits["real"] = 5
    assert dv.clean_hits(hits) == {"real": 5}
    rows = dv.clean_omitted(
        ["junk"] * 128 + [{"name": "real.txt", "hits": {"a": 1}}])
    assert rows == ({"name": "real.txt", "hits": {"a": 1},
                     "total": 1},)

    class Report:
        def to_dict(self):
            return {"ok": True, "critical_count": 0,
                    "warning_count": 0,
                    "findings": ["junk"] * 100 + [
                        {"code": "A", "severity": "high",
                         "user_message": "real finding"}]}
    monkeypatch.setattr(
        "src.observability.production.validate_production_config",
        lambda: Report())
    payload = gb._selfcheck_payload()
    assert len(payload["findings"]) == 1


def test_hardlink_log_escape_and_labelled_log_name(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("OUTSIDE-LINE\n", encoding="utf-8")
    logs = tmp_path / "logs"
    logs.mkdir()
    try:
        os.link(outside, logs / "evil.log")
    except OSError:
        pass
    else:
        assert dv.contained_file(logs / "evil.log", logs) is None
        for collected in (gb._collect_logs(logs),
                          dd._collect_logs(logs)):
            assert "OUTSIDE-LINE" not in "\n".join(
                collected.values())
    (logs / "my pin is 1234.log").write_text(
        "labelled-line\n", encoding="utf-8")
    (logs / "real.log").write_text("real-line\n", encoding="utf-8")
    desktop = dd._collect_logs(logs)
    assert "my pin is 1234" not in "\n".join(desktop.values())
    assert "real-line" in "\n".join(desktop.values())
    gateway = gb._collect_logs(logs)
    assert "labelled-line" not in "\n".join(gateway.values())
    # The generated README must not trip its own leak scan
    # (upstream redaction tightening made its exclusion list
    # read as a credential field, blocking every export).
    from src.common.leak_scan import scan_text

    assert scan_text(dd._readme_text([], included=5)) == {}
