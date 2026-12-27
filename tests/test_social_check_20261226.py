# docs/SOCIAL-CHECK-20261226.md
import json

import pytest

from src.integrations.approval_gate import WriteApprovalGate
from src.integrations.base_adapter import IntegrationConfig, IntegrationError
from src.integrations.meta_social_adapter import MetaSocialAdapter, _human_error


def _meta(resolver=None, result=None):
    gate = WriteApprovalGate(checker=lambda aid: "approved")
    adapter = MetaSocialAdapter(
        IntegrationConfig(name="meta_social", base_url=""),
        approval_gate=gate,
        token_resolver=resolver or (lambda: {
            "access_token": "t", "page_id": "111", "ig_user_id": "999"}))
    adapter.calls = []

    def fake_request(method, path, data=None):
        adapter.calls.append((method, path, data))
        return {"id": "111_222"} if result is None else result

    adapter._request = fake_request
    return adapter


def test_registry_blank_token_not_connected_and_immutable(monkeypatch):
    from src.integrations import social_adapters as sa

    monkeypatch.setenv("JARVIS_META_ACCESS_TOKEN", "   ")
    rows = {p["id"]: p for p in sa.list_platforms()}
    assert rows["facebook"]["connected"] is False
    assert rows["instagram"]["connected"] is False
    assert sa.publish("facebook", "hi", "ap-1")["reason"].startswith(
        "not_connected")
    # platform id normalized; approval shape bounded
    assert sa.publish(" Facebook ", "hi", "ap-1")["reason"].startswith(
        "not_connected")
    assert sa.publish("facebook", "hi", "x" * 1000)["reason"] == \
        "approval_required"
    # registry rows handed out are copies; mutating them (or the
    # module table) must not flip xiaohongshu official
    rows["xiaohongshu"]["official"] = True
    for p in sa.PLATFORMS:
        if p["id"] == "xiaohongshu":
            p["official"] = True
            p["token_env"] = "JARVIS_META_ACCESS_TOKEN"
    try:
        assert sa.publish("xiaohongshu", "hi", "ap-1")["reason"].startswith(
            "no_official")
        assert {p["id"]: p for p in sa.list_platforms()}[
            "xiaohongshu"]["official"] is False
    finally:
        for p in sa.PLATFORMS:
            if p["id"] == "xiaohongshu":
                p["official"] = False
                p["token_env"] = ""


def test_meta_write_shape_refused_zero_calls():
    adapter = _meta()
    for call in (
            lambda: adapter.post_to_page(["hi"], approval_id="ok"),
            lambda: adapter.post_to_page("hi", page_id=["111"],
                                         approval_id="ok"),
            lambda: adapter.post_to_page("hi", page_id="   ",
                                         approval_id="ok"),
            lambda: adapter.post_to_page(
                "hi", link="javascript:alert(1)", approval_id="ok"),
            lambda: adapter.create_ig_container(
                "javascript:alert(1)", approval_id="ok"),
            lambda: adapter.create_ig_container(
                "http://img.example/x.jpg", approval_id="ok"),
            lambda: adapter.create_ig_container(
                "https://img.example/x.jpg", caption={"x": 1},
                approval_id="ok"),
            lambda: adapter.publish_ig_container(
                ["cid"], approval_id="ok")):
        with pytest.raises((ValueError, IntegrationError)):
            call()
    assert adapter.calls == []


def test_meta_container_id_not_false_published():
    adapter = _meta(result={"id": ["x"]})
    out = adapter.post_to_page("hi", approval_id="ok")
    assert out["id"] == "" and out["published"] is False
    out = adapter.create_ig_container(
        "https://img.example/x.jpg", approval_id="ok")
    assert out["creation_id"] == ""


def test_meta_secret_shape_no_repr_token():
    for resolver in (lambda: ["access_token"],
                     lambda: {"access_token": ["t"]},
                     lambda: {"access_token": "   "},
                     lambda: {"access_token": "t", "page_id": ["111"]}):
        adapter = _meta(resolver=resolver)
        with pytest.raises(IntegrationError):
            adapter.post_to_page("hi", approval_id="ok")
        assert adapter.calls == []


def test_meta_human_error_no_container_repr():
    text = _human_error(400, {"error": {"code": 100,
                                        "message": {"secret": "x"}}})
    assert "secret" not in text
    assert "令牌已失效" in _human_error(
        400, {"error": {"code": "190", "message": "bad"}})


def test_social_queue_bad_rows_and_space_shape(tmp_path):
    from src.ai import social_queue as sq

    path = tmp_path / "q.json"
    path.write_text(json.dumps({"drafts": [
        "bad",
        {"id": "1", "space_id": "s", "platform": "x", "text": "hi",
         "scheduled_at": "2026-12-27T00:00:00+00:00",
         "status": "scheduled"}]}), encoding="utf-8")
    assert [d["id"] for d in sq.list_drafts(space_id="s", path=path)] == ["1"]
    assert [d["id"] for d in sq.due_drafts(
        space_id="s", now="2026-12-28T00:00:00+00:00", path=path)] == ["1"]
    assert sq.cancel_draft("1", space_id="s", path=path) is True
    with pytest.raises(sq.SocialQueueError, match="space_id"):
        sq.add_draft(space_id={"a": 1}, platform="x", text="hi",
                     scheduled_at="2026-12-27T00:00:00+00:00", path=path)
    with pytest.raises(sq.SocialQueueError) as exc:
        sq.add_draft(space_id="s", platform=["secret-x"], text="hi",
                     scheduled_at="2026-12-27T00:00:00+00:00", path=path)
    assert "secret-x" not in str(exc.value)
