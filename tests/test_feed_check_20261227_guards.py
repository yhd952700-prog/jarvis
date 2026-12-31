"""feed-check 20261227 guards: market-intel feed digest shapes.

Adapter envelope/build/unwrap/client/sidecar, caller entry/
topic shapes and verdict backfill fail closed; garbage never
stringifies into a digest, markdown, or IPC. Fake judge /
transport and fake secrets throughout; probes temp only.
"""
from __future__ import annotations

import pytest

from src.data_ops import market_intel as digest
from src.dual_engine import market_intel_judgement as mi

SECRET = "sk-feedsecret123"


def _fake_judge(captured=None, override=None):
    """Exact TS-emitted verdict shapes for staged facts."""
    def fake(envelope, params):
        if captured is not None:
            captured.append((envelope, params))
        phase = params.get("phase")
        if override and phase in override:
            value = override[phase]
            return value(params) if callable(value) else value
        if phase == "space":
            return {"action": "refuse_space"
                    if params["space_blank"] else "space_ok"}
        if phase == "entries_gate":
            ok = params["entries_is_list"] \
                and params["entries_len"] <= 2000
            return {"action": "entries_ok" if ok
                    else "refuse_entries"}
        if phase == "topics_gate":
            ok = params["topics_is_dict"] \
                and params["topics_len"] <= 50
            return {"action": "topics_ok" if ok
                    else "refuse_topics"}
        if phase == "limit_gate":
            ok = params["limit_is_int"] \
                and not params["limit_below_one"]
            return {"action": "limit_ok" if ok
                    else "refuse_limit"}
        if phase == "digest":
            items, seen, dup, foreign = [], set(), 0, 0
            for row in params["rows"]:
                if not row["is_dict"]:
                    return {"action": "refuse_entry"}
                if row["owner_nonempty"] \
                        and not row["owner_eq_space"]:
                    foreign += 1
                    continue
                if not row["title_nonempty"]:
                    continue
                if row["title_id"] in seen:
                    dup += 1
                    continue
                seen.add(row["title_id"])
                matched = [i for i, hit
                           in enumerate(row["topic_matches"]) if hit]
                items.append({
                    "entry_index": row["entry_index"],
                    "topics": matched,
                    "has_tag": bool(matched),
                    "has_source": row["source_nonempty"],
                    "has_summary": row["summary_nonempty"]})
            return {"action": "digest",
                    "duplicates_dropped": dup,
                    "foreign_dropped": foreign,
                    "summary_limit": 500, "items": items}
        if phase == "slice":
            limit = int(params["limit_text"])
            count = params["item_count"]
            kept = max(count + limit, 0) if limit < 0 \
                else min(limit, count)
            return {"action": "slice", "kept": kept}
        if phase == "finish":
            return {"action": "finish",
                    "total_in": params["total_in"]}
        raise AssertionError(phase)
    return fake


def _install_fake(monkeypatch, captured=None, override=None):
    fake = _fake_judge(captured, override)
    monkeypatch.setattr(
        mi, "judge",
        lambda method, envelope, params: fake(envelope, params))


@pytest.fixture
def fake(monkeypatch):
    captured = []
    _install_fake(monkeypatch, captured)
    return captured


def test_adapter_envelope_and_build():
    assert mi.envelope_space_id({"api_key": SECRET}) \
        == "global_legacy"
    assert mi.envelope_space_id("x" * 100000) == "global_legacy"
    assert mi.envelope_space_id(" s1 ") == "s1"
    for method, space, params in (
            (["x"], "s", {}), (SECRET, "s", {}),
            ("market_intel", {"api_key": SECRET}, {}),
            ("market_intel", "x" * 100000, {}),
            ("market_intel", "s", "abc"),
            ("market_intel", "s", {"phase": {"api_key": SECRET}})):
        with pytest.raises(mi.MarketIntelContractError) as caught:
            mi.build_request(method, space, params)
        assert SECRET not in str(caught.value)
    req = mi.build_request(
        "market_intel", "s",
        {"phase": "space", "api_key": SECRET,
         "space_blank": False})
    assert SECRET not in repr(req)
    assert req["params"] == {"phase": "space",
                             "space_blank": False}


def test_unwrap_client_sidecar():
    for response in (["x"], None, "x",
                     {"ok": "false", "result": {}},
                     {"ok": False, "error": {
                         "name": {"api_key": SECRET},
                         "message": {"t": SECRET},
                         "reason": "bad_facts",
                         "params": {"api_key": SECRET}}}):
        with pytest.raises(mi.MarketIntelContractError) as caught:
            mi.unwrap_response(response)
        assert SECRET not in str(caught.value)
    assert mi.unwrap_response(
        {"ok": True, "result": {"action": "space_ok"}}) \
        == {"action": "space_ok"}

    def boom(request):
        raise RuntimeError(SECRET)

    with pytest.raises(Exception) as caught:
        mi.MarketIntelClient(boom).call(
            "market_intel", "s", {"phase": "space"})
    assert SECRET not in str(caught.value)

    seen = []

    class Sidecar:
        def call(self, *args, **kwargs):
            seen.append((args, kwargs))
            return {"outcome": ["x"]}

    transport = mi.sidecar_transport(Sidecar())
    with pytest.raises(Exception):
        transport({"method": "market_intel", "space_id": "s",
                   "params": {"phase": "space"}})
    seen.clear()
    with pytest.raises(Exception):
        transport({"method": "market_intel",
                   "space_id": {"api_key": SECRET},
                   "params": {"api_key": SECRET}})
    assert seen == []


def test_caller_entry_shapes(fake):
    with pytest.raises(digest.MarketIntelError):
        digest.build_digest(space_id={"api_key": SECRET},
                            entries=[{"title": "T"}])
    out = digest.build_digest(space_id="s", entries=[{
        "title": {"api_key": SECRET},
        "url": "javascript:alert(1)",
        "source": {"t": SECRET}, "summary": {"t": SECRET}}])
    assert SECRET not in repr(out)
    assert out["items"] == [] or out["items"][0]["url"] == ""
    out = digest.build_digest(space_id="s", entries=[{
        "title": "T\n# Forged\n- evil",
        "url": "https://e.test/1",
        "source": "x\n- forged",
        "summary": "a\n# forged"}],
        topics={"t\n# forged": ["t"]})
    assert "\n# Forged" not in out["digest_markdown"]
    assert "\n- forged" not in out["digest_markdown"]
    assert "\n# forged" not in out["digest_markdown"]
    out = digest.build_digest(space_id="s", entries=[{
        "title": "x" * 500000,
        "url": "https://e.test/" + "y" * 100000}])
    assert len(out["items"][0]["title"]) <= 500
    assert len(out["items"][0]["url"]) <= 2048

    class EvilDict(dict):
        def get(self, *args):
            raise RuntimeError(SECRET)

    with pytest.raises(digest.MarketIntelError) as caught:
        digest.build_digest(space_id="s",
                            entries=[EvilDict(title="T")])
    assert SECRET not in str(caught.value)


def test_caller_topic_shapes(fake):
    out = digest.build_digest(
        space_id="s", entries=[{"title": "GPU news"}],
        topics={"chips": "gpu"})
    assert out["items"][0]["topics"] == []
    out = digest.build_digest(
        space_id="s",
        entries=[{"title": "x " + str({"api_key": SECRET})}],
        topics={"t": [{"api_key": SECRET}]})
    assert out["items"][0]["topics"] == []
    out = digest.build_digest(
        space_id="s", entries=[{"title": "GPU news"}],
        topics={"chips": ["gpu"]})
    assert out["items"][0]["topics"] == ["chips"]


def test_verdict_backfill(monkeypatch):
    entries = [{"space_id": "s", "title": "Mine"},
               {"space_id": "other", "title": "ForeignTitle"}]
    overrides = [
        {"digest": {"action": "digest",
                    "duplicates_dropped": 999,
                    "foreign_dropped": 999,
                    "summary_limit": 999999,
                    "items": [{"entry_index": -1,
                               "topics": [-1], "has_tag": True,
                               "has_source": False,
                               "has_summary": False}],
                    "api_key": SECRET}},
        {"slice": {"action": "slice", "kept": 999}},
        {"slice": {"action": "slice", "kept": -1}},
        {"finish": {"action": "finish", "total_in": 999,
                    "api_key": SECRET}},
        {"space": ["x"]},
        {"space": {"action": "whatever"}},
        {"digest": lambda p: {
            "action": "digest", "duplicates_dropped": 0,
            "foreign_dropped": 1, "summary_limit": -1,
            "items": [{"entry_index": 0, "topics": [],
                       "has_tag": False, "has_source": False,
                       "has_summary": True}]}},
    ]
    for override in overrides:
        _install_fake(monkeypatch, override=override)
        with pytest.raises(digest.MarketIntelError) as caught:
            digest.build_digest(
                space_id="s", entries=entries,
                topics={"t": ["mine"]})
        assert SECRET not in str(caught.value)
        assert "ForeignTitle" not in str(caught.value)


def test_legitimate_digest_preserved(fake):
    entries = [
        {"space_id": "space-a", "title": "AI Chips Surge!",
         "url": "https://example.test/1", "source": "wire",
         "summary": "GPU demand grows"},
        {"space_id": "space-a", "title": "ai chips surge",
         "url": "https://example.test/2", "source": "blog",
         "summary": "duplicate"},
        {"space_id": "space-b", "title": "Foreign item"},
        {"title": "  "},
        {"title": "Local News", "summary": ""},
    ]
    out = digest.build_digest(
        space_id="space-a", entries=entries,
        topics={"chips": ["gpu", "chip"], "none": ["zzz"]})
    assert out["kept"] == 2
    assert out["duplicates_dropped"] == 1
    assert out["foreign_dropped"] == 1
    assert out["items"][0]["topics"] == ["chips"]
    assert out["digest_markdown"] == (
        "# 市场情报摘要（space-a）\n\n"
        "- AI Chips Surge! [chips]（来源：wire）\n"
        "  GPU demand grows\n"
        "- Local News\n")
    out = digest.build_digest(
        space_id="s", entries=[{"title": t} for t in "ABC"],
        limit=True)
    assert out["kept"] == 1
