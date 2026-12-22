"""be_suggest_c judgement sole authority is the TS core (163A)."""
from __future__ import annotations

import io
import json
import zipfile
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from src.dual_engine import suggest_c_judgement as contract
from src.gateway.be_suggest_c import (
    calendar_conflicts,
    email_attachment_meta,
    member_checksums,
    plugin_scaffold,
    plugin_validate,
    verify_export_archive,
)


def test_bundle_and_plugin_judged_by_ts_core():
    members = {"memories.json": b"[]"}
    manifest = {"format": "jarvis.personal-data.export.v1",
                "member_sha256": member_checksums(members),
                "import_supported": {"memories": {}}}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("manifest.json", json.dumps(manifest))
        z.writestr("memories.json", b"[]")
    out = verify_export_archive(buf.getvalue())
    assert out["ok"]
    assert out["verified_members"] == 1
    assert not verify_export_archive(b"nope")["ok"]
    pkg = plugin_scaffold("My Plugin")
    assert pkg["name"] == "my-plugin"
    assert plugin_validate(pkg)["ok"]
    pkg["permissions"] = {"actions": ["bogus.act"]}
    assert not plugin_validate(pkg)["ok"]


def test_email_and_calendar_judged_by_ts_core():
    meta = email_attachment_meta({"attachments": [
        {"filename": "a.pdf", "mimeType": "application/pdf",
         "size": 3}]})
    assert meta[0]["mime"] == "application/pdf"
    assert meta[0]["size"] == 3
    now = datetime.now(UTC)
    ev = SimpleNamespace(id="1", title="会", start=now,
                         end=now + timedelta(hours=1))
    assert calendar_conflicts(
        [ev], now + timedelta(minutes=30), now + timedelta(hours=2))


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        plugin_scaffold("x")
