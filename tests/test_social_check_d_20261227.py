"""social-check-d 20261227: verdict refill / ledger / evil shapes."""
import json
from unittest.mock import patch

import pytest

from src.ai import social_queue as sq
from src.common.social_value import (
    soc_draft_row, soc_id_or_raise, soc_platform_row, soc_secret_dict)
from src.integrations import social_adapters as sa


class EvilDict(dict):
    def get(self, *a, **k):
        raise RuntimeError("SECRET-EVIL")


ROWS = [
    {"id": "a", "space_id": "s1", "platform": "x", "text": "hi",
     "scheduled_at": "2026-01-01T00:00:00+00:00", "status": "scheduled"},
    {"id": "b", "space_id": "s2", "platform": "x", "text": "yo",
     "scheduled_at": "2026-01-01T00:00:00+00:00", "status": "scheduled"},
]


def _write(tmp_path, rows=ROWS, **extra):
    p = tmp_path / "q.json"
    p.write_text(json.dumps({"drafts": rows, **extra}))
    return p


def test_evil_dict_rows_and_secret_bounded():
    assert soc_platform_row(EvilDict(id="x")) is None
    assert soc_draft_row(EvilDict(id="a")) == {}
    assert soc_secret_dict(EvilDict(access_token="t")) == {}
    huge = {f"k{i}": "x" * 5000 for i in range(100)}
    out = soc_secret_dict(huge)
    assert len(out) <= 32
    assert all(len(v) <= 4096 for v in out.values())
    assert soc_secret_dict({"access_token": "tok", "page_id": "123",
                            "nested": {"token": "s"}}) == {
        "access_token": "tok", "page_id": "123"}


def test_token_env_and_id_shapes():
    row = soc_platform_row({"id": "facebook", "token_env": "PATH"})
    assert row["token_env"] == ""
    row = soc_platform_row(
        {"id": "facebook", "token_env": "JARVIS_META_ACCESS_TOKEN"})
    assert row["token_env"] == "JARVIS_META_ACCESS_TOKEN"
    for bad in ("..", "123?fields=access_token", "a#b", "a@b", ".hidden"):
        with pytest.raises(ValueError):
            soc_id_or_raise(bad)
    assert soc_id_or_raise("123_456-7.8:9") == "123_456-7.8:9"


def test_registry_dedupe_and_evil(monkeypatch):
    monkeypatch.setattr(sa, "_REGISTRY", [
        {"id": "facebook", "order": 1, "official": True,
         "token_env": "PATH"},
        {"id": "facebook", "order": 1, "official": True,
         "token_env": "HOME"},
        EvilDict(id="x"),
    ])
    rows = sa.list_platforms()
    assert [r["id"] for r in rows] == ["facebook"]
    assert rows[0]["connected"] is False


def test_ledger_dup_keys_and_extra_secret(tmp_path):
    p = tmp_path / "q.json"
    p.write_text('{"drafts":[],"drafts":[],"api_key":"SECRET"}')
    with pytest.raises(sq.SocialQueueError):
        sq._load(p)
    p2 = _write(tmp_path, rows=[], api_key="TOPSECRET")
    assert sq._load(p2) == {"drafts": []}


def test_verdict_indices_cross_space(tmp_path):
    p = _write(tmp_path)
    for indices in ([-1], [1], [True], [0, 0], [99], ["0"]):
        with patch.object(
                sq, "_judge",
                side_effect=lambda s, ph, pa, idx=indices:
                {"action": "ok", "indices": idx} if ph == "list"
                else {"action": "ok"}):
            assert sq.list_drafts(space_id="s1", path=p) == [] \
                if indices != [0, 0] else \
                len(sq.list_drafts(space_id="s1", path=p)) == 1


def test_verdict_index_cancel_request_cross_space(tmp_path):
    for idx in (-1, 1, True, 99):
        p = _write(tmp_path)
        with patch.object(
                sq, "_judge",
                side_effect=lambda s, ph, pa, i=idx:
                {"action": "cancel", "index": i} if ph == "cancel"
                else {"action": "ok"}):
            assert sq.cancel_draft("a", space_id="s1", path=p) is False
        assert json.loads(p.read_text())["drafts"][1]["status"] \
            == "scheduled"
        p = _write(tmp_path)
        with patch.object(
                sq, "_judge",
                side_effect=lambda s, ph, pa, i=idx:
                {"action": "ok", "index": i} if ph == "request"
                else {"action": "ok"}):
            with pytest.raises(sq.SocialQueueError):
                sq.request_publish(space_id="s1", draft_id="a", path=p)


def test_verdict_text_len_and_probe_shapes(tmp_path):
    for tl in (-1, 10 ** 9, "5", True, None):
        p = _write(tmp_path, rows=[])
        with patch.object(sq, "_judge",
                          side_effect=lambda s, ph, pa, t=tl:
                          {"action": "ok", "text_len": t}):
            with pytest.raises(sq.SocialQueueError):
                sq.add_draft(
                    space_id="s1", platform="x", text="hello world",
                    scheduled_at="2026-01-01T00:00:00+00:00", path=p)
    class EvilStr(str):
        def __str__(self):
            raise RuntimeError("SECRET")
    assert sq._probe_time(EvilStr("2026-01-01T00:00:00+00:00")) \
        == (None, False, False)
    assert sq._probe_time({"x": "SECRET"}) == (None, False, False)
    with pytest.raises(sq.SocialQueueError):
        sq._store_path("/tmp/\x00.json")
