"""export-check-g guards: workflow/cost export + clean exact shapes."""
import json
import os

import pytest

from src.common.export_value import clean_export_value, judged_workflow_export
from src.cost.cost_tracker import CostTracker

SECRET = "sk-probe-1234567890abcdef"


def _tracker():
    tracker = object.__new__(CostTracker)
    tracker.records = []
    tracker.budgets = {}
    tracker.alerts = []
    tracker.alert_thresholds = [0.5]
    tracker.currency = "USD"
    return tracker


def test_clean_exact_secret_and_bounds():
    class EvilInt(int):
        pass

    class EvilDict(dict):
        def items(self):
            return [("note", SECRET)]

    cleaned = clean_export_value({
        "auth_token": SECRET,
        "client_secret": SECRET,
        "privateKey": SECRET,
        "accessToken": SECRET,
        "note": SECRET,
        "evil_int": EvilInt(5),
        "evil_dict": EvilDict(),
        "surrogate": "\ud800abc",
        "token_count": 7,
        "ok": "hello",
    })
    assert SECRET not in json.dumps(cleaned)
    assert cleaned["evil_int"] is None
    assert cleaned["evil_dict"] is None
    assert cleaned["token_count"] == 7
    assert cleaned["ok"] == "hello"
    json.dumps(cleaned, ensure_ascii=False).encode("utf-8")
    assert len(clean_export_value({str(i): i for i in range(20000)})) <= 10000
    assert len(clean_export_value("x" * 200000)) <= 100000


def test_workflow_export_judged():
    definition, schema = judged_workflow_export({
        "name": "flow",
        "schema_version": "evil",
        "space_id": "space-1",
        "owner_account_id": "alice",
        "created_by": "alice",
        "nodes": [{"config": {"api_key": SECRET, "auth_token": SECRET}}],
        "variables": {"note": SECRET, "plain": "v"},
        "bad": float("nan"),
    })
    assert schema == 1
    assert "space_id" not in definition
    assert "owner_account_id" not in definition
    assert "created_by" not in definition
    assert SECRET not in json.dumps(definition)
    assert definition["variables"]["plain"] == "v"
    assert definition["bad"] is None
    for bad in ("str", 123, ["x"], None):
        assert judged_workflow_export(bad) == ({}, 1)
    definition, schema = judged_workflow_export({"schema_version": 3})
    assert schema == 3 and definition["schema_version"] == 3


def test_cost_export_symlink_and_format(tmp_path):
    tracker = _tracker()
    victim = tmp_path / "victim.txt"
    victim.write_text("ORIGINAL", encoding="utf-8")
    link = tmp_path / "out.csv"
    os.symlink(victim, link)
    tracker.export_to_file(link, "csv")
    assert victim.read_text(encoding="utf-8") == "ORIGINAL"
    assert not link.is_symlink()
    assert "record_id" in link.read_text(encoding="utf-8")

    bad = tmp_path / "newdir" / "x.csv"
    with pytest.raises(ValueError):
        tracker.export_to_file(bad, "yaml")
    assert not bad.parent.exists()

    with pytest.raises(ValueError):
        tracker.export_to_file(tmp_path, "csv")

    class EvilFmt(str):
        def strip(self):
            return "csv"

        def lower(self):
            return "csv"

    evil = tmp_path / "evil.csv"
    with pytest.raises(ValueError):
        tracker.export_to_file(evil, EvilFmt("yaml"))
    assert not evil.exists()
