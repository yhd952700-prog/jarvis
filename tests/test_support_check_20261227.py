"""support-check: support draft residual shapes fail-closed."""
from __future__ import annotations

import json

import pytest

import src.ai.support_draft as sd

SECRET = "sk-SECRET123"


def _judge(space, phase, params):
    if phase == "space":
        return {"action": "ok" if params["space_len"] else "raise_space"}
    if phase == "load":
        return {"action": "empty" if params["file_state"] == 0 else "ok"}
    if phase == "list":
        return {"indices": [i for i, r in enumerate(params["rows"])
                             if r["space_match"] and (
                                 not params["status_filter_present"]
                                 or r["status_match"])]}
    if phase == "send_gate":
        return {"action": "ok"}
    if phase == "send_row":
        for i, r in enumerate(params["rows"]):
            if r["match"]:
                return ({"action": "send", "index": i}
                        if r["status_code"] == 1
                        else {"action": "raise_not_approved"})
        return {"action": "raise_missing"}
    if phase == "transition":
        for i, r in enumerate(params["rows"]):
            if r["match"]:
                if r["status_code"] == params["expect_code"]:
                    return {"action": "transition", "index": i,
                            "apply_edit": bool(params["edit_present"]),
                            "target_status": "sent", "edit_len": 10}
                return {"action": "raise_status", "index": i}
        return {"action": "missing"}
    return {"action": "ok"}


@pytest.fixture(autouse=True)
def _fake(monkeypatch):
    monkeypatch.setattr(sd, "_judge", _judge)


def test_container_space_refused_no_echo(tmp_path):
    with pytest.raises(sd.SupportDraftError) as exc:
        sd.list_drafts(space_id={"k": SECRET}, path=tmp_path / "d.json")
    assert SECRET not in str(exc.value)


def test_garbage_rows_skipped_no_secret_riding(tmp_path):
    path = tmp_path / "d.json"
    path.write_text(json.dumps({"drafts": [
        "junk",
        {"id": "a", "space_id": "s1", "status": "approved",
         "channel": "mail", "customer": "c", "message": "m",
         "draft": "hi", "tier": "template", "extra": SECRET},
        {"id": "b", "space_id": "s1", "status": "approved",
         "channel": {"k": SECRET}, "customer": "c", "draft": "x"},
    ], "evil": SECRET}))
    rows = sd.list_drafts(space_id="s1", path=path)
    assert [r["id"] for r in rows] == ["a"]
    assert SECRET not in json.dumps(rows)


def test_send_garbage_row_never_reaches_sender(tmp_path):
    path = tmp_path / "d.json"
    path.write_text(json.dumps({"drafts": [
        {"id": "a", "space_id": "s1", "status": "approved",
         "channel": {"k": SECRET}, "customer": ["x"],
         "draft": {"k": SECRET}}]}))
    sent = []
    with pytest.raises(sd.SupportDraftError):
        sd.send_draft("a", space_id="s1",
                      sender=lambda *a: sent.append(a), path=path)
    assert sent == []


def test_noncallable_sender_refused(tmp_path):
    with pytest.raises(sd.SupportDraftError):
        sd.send_draft("a", space_id="s1", sender="x",
                      path=tmp_path / "d.json")
