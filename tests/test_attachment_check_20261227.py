"""attachment-check 20261227: chat attachment backfill + email meta judging."""
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from src.gateway import be_suggest_c as S
from src.gateway import chat as C
from src.gateway import files as F

SECRET = {"api_key": "SECRET"}


class Evil(str):
    def __str__(self):
        raise RuntimeError("SECRET hook")
    __hash__ = str.__hash__


@pytest.fixture()
def ws(tmp_path, monkeypatch):
    d = tmp_path / "accounts" / "alice"
    d.mkdir(parents=True)
    (d / "real.txt").write_bytes(b"hello")
    monkeypatch.setattr(F, "_workspace_root", lambda: str(tmp_path))
    monkeypatch.setattr(C, "_root_principal", lambda: "root")
    return tmp_path


def _req(items):
    return SimpleNamespace(attachments=items)


def _item(path, name=None, size=None):
    return SimpleNamespace(path=path, name=name, size=size)


def test_chat_attachment_name_size_disk_measured(ws):
    # client-supplied name/size never trusted: disk backfill only
    out = C._validated_attachments(_req([_item(
        "accounts/alice/real.txt", name="evil\nname.txt", size=999999)]),
        "alice")
    assert out == [{"path": "accounts/alice/real.txt",
                    "name": "real.txt", "size": 5}]
    for name, size in ((SECRET, SECRET), ("n" * 5000, True),
                       (None, -5), (123, "5")):
        out = C._validated_attachments(_req([_item(
            "accounts/alice/real.txt", name=name, size=size)]), "alice")
        assert out[0]["name"] == "real.txt" and out[0]["size"] == 5


def test_chat_attachment_shapes_judged(ws):
    for items in ("accounts/alice/real.txt",
                  {"path": "accounts/alice/real.txt"},
                  [_item(SECRET)], [_item(Evil("accounts/alice/real.txt"))],
                  [_item("accounts/alice/" + "x" * 5000)],
                  [_item("accounts/alice/real.txt\x00.png")],
                  [SECRET], [None],
                  [_item("accounts/alice/real.txt")] * 11):
        with pytest.raises(HTTPException) as e:
            C._validated_attachments(_req(items), "alice")
        assert "SECRET" not in str(e.value.detail)
    assert C._validated_attachments(_req(None), "alice") == []
    assert C._validated_attachments(_req([]), "alice") == []


def test_chat_attachment_model_strict():
    for kw in ({"path": "a/b.txt", "size": "5"},
               {"path": "a/b.txt", "size": True},
               {"path": "a/b.txt", "name": "x\ny"},
               {"path": "a/b\x00.txt"},
               {"path": "a/" + "x" * 2000}):
        with pytest.raises(ValidationError):
            C.ChatAttachment(**kw)
    with pytest.raises(ValidationError):
        C.ChatRequest(message="hi",
                      attachments=[{"path": "a/b.txt"}] * 11)
    ok = C.ChatRequest(message="hi",
                       attachments=[{"path": "a/b.txt", "size": 5}])
    assert ok.attachments[0].size == 5


def test_email_meta_container_shapes_judged(monkeypatch):
    monkeypatch.setattr(S, "_judge", lambda m, p: {
        "error_source": None, "selected": []})
    out = S.email_attachment_meta({"attachments": [{
        "filename": SECRET, "mime": {"x": 1}, "size": "abc"}]})
    assert out == [] or "SECRET" not in str(out)
    out = S.email_attachment_meta({"attachments": [{
        "filename": Evil("a.txt"), "mime": "text/plain", "size": 3}]})
    assert out == [] or "SECRET" not in str(out)
    # garbage size never re-raises the raw probe error
    monkeypatch.setattr(S, "_judge", lambda m, p: {
        "error_source": None, "selected": [{
            "index": 0, "mime_source": "mime", "filename_take": 5,
            "size": "0"}]})
    out = S.email_attachment_meta({"attachments": [{
        "filename": "a.txt", "mime": "text/plain", "size": SECRET}]})
    assert out[0]["size"] == 0


def test_email_meta_verdict_backfill_judged(monkeypatch):
    msg = {"attachments": [
        {"filename": "a.txt", "mime": "text/plain", "size": 3},
        {"filename": "b.txt", "mime": "text/plain", "size": 4}]}
    bad_verdicts = [
        {"selected": [{"index": -1, "mime_source": "mime",
                       "filename_take": 200, "size": "3"}]},
        {"selected": [{"index": 0, "mime_source": "evil",
                       "filename_take": 200, "size": "3"}]},
        {"selected": [{"index": 0, "mime_source": "mime",
                       "filename_take": "x", "size": "3"}]},
        {"selected": [{"index": 0, "mime_source": "mime",
                       "filename_take": 200,
                       "size": "999999999999999999999"}]},
        {"selected": "abc"},
        {"selected": [{"index": 0, "mime_source": "mime",
                       "filename_take": -1, "size": "-5"}]},
        {"error_source": "item:0:probe", "selected": []},
        {"selected": [{"index": 0, "mime_source": "mime",
                       "filename_take": 200, "size": "4"}]},
        {"selected": [{"index": 0, "mime_source": "mime_type",
                       "filename_take": 200, "size": "3"}]},
        {"selected": [{"index": 0, "mime_source": "mime",
                       "filename_take": 200, "size": "3",
                       "api_key": "SECRET"}]},
        "garbage",
    ]
    for verdict in bad_verdicts:
        monkeypatch.setattr(S, "_judge",
                            lambda m, p, v=verdict: v)
        with pytest.raises(Exception) as e:
            S.email_attachment_meta(msg)
        assert "SECRET" not in str(e.value)
    # legitimate verdict still works
    monkeypatch.setattr(S, "_judge", lambda m, p: {
        "error_source": None,
        "selected": [
            {"index": 0, "mime_source": "mime",
             "filename_take": 5, "size": "3"},
            {"index": 1, "mime_source": "mime",
             "filename_take": 5, "size": "4"}]})
    assert S.email_attachment_meta(msg) == [
        {"filename": "a.txt", "mime": "text/plain", "size": 3},
        {"filename": "b.txt", "mime": "text/plain", "size": 4}]


def test_email_meta_unbounded_judged(monkeypatch):
    seen = {}

    def fake_judge(method, params):
        seen["items"] = params["items"]
        return {"error_source": None, "selected": [{
            "index": i, "mime_source": "empty",
            "filename_take": 200, "size": "1"}
            for i in range(len(params["items"]))]}

    monkeypatch.setattr(S, "_judge", fake_judge)
    S.email_attachment_meta({"attachments": [
        {"filename": "x" * 100000, "size": 1}] * 5000})
    assert len(seen["items"]) <= 100
    assert all(i["filename_len"] <= 100000 for i in seen["items"])
