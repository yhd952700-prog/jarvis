# docs/SOCIAL-CHECK-20261226.md residual batch
import json

import pytest

from src.ai import social_queue as sq
from src.common.social_value import soc_secret_dict, soc_url_or_raise
from src.integrations.approval_gate import WriteApprovalGate
from src.integrations.base_adapter import IntegrationConfig
from src.integrations.meta_social_adapter import MetaSocialAdapter


class _Eq:
    def __eq__(self, other):
        return True
    __hash__ = object.__hash__


def _write(path, rows):
    path.write_text(json.dumps({"drafts": rows}))


def _row(**kw):
    row = {"id": "a1", "space_id": "s1", "platform": "x",
           "text": "hi", "scheduled_at": "2026-12-27T00:00:00+00:00",
           "status": "scheduled"}
    row.update(kw)
    return row


def test_eq_draft_id_cannot_impersonate(tmp_path):
    p = tmp_path / "q.json"
    _write(p, [_row()])
    with pytest.raises(sq.SocialQueueError):
        sq.request_publish(space_id="s1", draft_id=_Eq(), path=p)
    assert sq.cancel_draft(_Eq(), space_id="s1", path=p) is False
    assert json.loads(p.read_text())["drafts"][0]["status"] == "scheduled"


def test_stored_garbage_fields_do_not_ride(tmp_path):
    p = tmp_path / "q.json"
    _write(p, [_row(platform=["x"], text={"token": "SECRET"},
                    extra_token="SECRET2")])
    rows = sq.list_drafts(space_id="s1", path=p)
    assert "SECRET" not in json.dumps(rows)
    assert rows[0]["platform"] == "" and rows[0]["text"] == ""
    with pytest.raises(sq.SocialQueueError):
        sq.request_publish(space_id="s1", draft_id="a1", path=p)
    assert json.loads(p.read_text())["drafts"][0]["status"] == "scheduled"


def test_container_status_and_missing_time_do_not_crash(tmp_path):
    p = tmp_path / "q.json"
    _write(p, [_row(status=["scheduled"])])
    with pytest.raises(sq.SocialQueueError):
        sq.request_publish(space_id="s1", draft_id="a1", path=p)
    assert sq.cancel_draft("a1", space_id="s1", path=p) is False
    _write(p, [{"id": "a1", "space_id": "s1", "status": "scheduled"}])
    with pytest.raises(sq.SocialQueueError):
        sq.due_drafts(space_id="s1", now="2026-12-28T00:00:00+00:00",
                      path=p)


def test_container_path_judged(tmp_path):
    with pytest.raises(sq.SocialQueueError):
        sq.add_draft(space_id="s1", platform="x", text="hi",
                     scheduled_at="2026-12-27T00:00:00+00:00",
                     path=["x"])


def test_url_bad_port_and_secret_deepcopy_boom():
    with pytest.raises(ValueError):
        soc_url_or_raise("https://example.com:99999/x")

    class Boom:
        def __deepcopy__(self, memo):
            raise RuntimeError("boom")

    assert soc_secret_dict({"access_token": Boom()}) == {}


def test_meta_none_optionals_use_defaults():
    adapter = MetaSocialAdapter(
        IntegrationConfig(name="m", base_url=""),
        approval_gate=WriteApprovalGate(
            checker=lambda aid: "approved"),
        token_resolver=lambda: {"access_token": "t", "page_id": "111",
                                "ig_user_id": "999"})
    calls = []
    adapter._request = lambda m, p, data=None: (
        calls.append((m, p, data)), {"id": "1_2"})[1]
    out = adapter.post_to_page("hi", page_id=None, link=None,
                               approval_id="ap")
    assert out["published"] is True
    assert "link" not in calls[0][2]
    out = adapter.create_ig_container(
        "https://e.com/i.jpg", caption=None, ig_user_id=None,
        approval_id="ap")
    assert out["creation_id"] == "1_2"
