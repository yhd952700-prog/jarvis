import io, json, zipfile
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from src.gateway.be_suggest_c import (
    WebhookDeliveryStore, browser_isolation_key, calendar_conflicts,
    email_attachment_meta, member_checksums, plugin_scaffold,
    plugin_validate, verify_export_archive)

def test_bundle_verify():
    members = {"memories.json": b"[]"}
    manifest = {"format": "jarvis.personal-data.export.v1",
                "member_sha256": member_checksums(members),
                "import_supported": {"memories": {}}}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("manifest.json", json.dumps(manifest))
        z.writestr("memories.json", b"[]")
    out = verify_export_archive(buf.getvalue())
    assert out["ok"] and out["verified_members"] == 1
    assert not verify_export_archive(b"nope")["ok"]

def test_plugin_devkit():
    pkg = plugin_scaffold("My Plugin")
    assert plugin_validate(pkg)["ok"]
    pkg["permissions"] = {"actions": ["filesystem.delete"]}
    out = plugin_validate(pkg)
    assert out["ok"] and out["requires_approval"]
    pkg["permissions"] = {"actions": ["bogus.act"]}
    assert not plugin_validate(pkg)["ok"]

def test_webhook_dead_and_replay(tmp_path):
    store = WebhookDeliveryStore(tmp_path / "wh.db")
    did = store.enqueue("https://example.com/hook", {"a": 1}, space_id="s1")
    def fail(url, content, headers):
        assert headers["X-Jarvis-Signature"].startswith("sha256=")
        return SimpleNamespace(status_code=500)
    out = store.deliver(did, secret="k", sender=fail, max_attempts=2)
    assert out["status"] == "dead" and out["attempts"] == 2
    ok = store.replay(did, sender=lambda url, content, headers: SimpleNamespace(status_code=200))
    assert ok["status"] == "delivered"
    assert store.counts(space_id="s1")["delivered"] == 1

def test_mail_calendar_browser():
    assert email_attachment_meta({"attachments": [
        {"filename": "a.pdf", "mimeType": "application/pdf", "size": 3}]})[0]["size"] == 3
    now = datetime.now(timezone.utc)
    ev = SimpleNamespace(id="1", title="会", start=now, end=now + timedelta(hours=1))
    assert calendar_conflicts([ev], now + timedelta(minutes=30), now + timedelta(hours=2))
    assert browser_isolation_key(space_id="a", agent_id="b") != browser_isolation_key(space_id="c", agent_id="b")
