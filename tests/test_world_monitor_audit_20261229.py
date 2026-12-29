from src.common.situation_value import (
    brief_may_claim_escalation,
    judged_situation_brief,
)

BASE = dict(
    streams=("news", "maritime"),
    sources_attributed=True,
    fresh=True,
    ai_generated=True,
    ai_labelled=True,
    source_list_present=True,
    claim="escalation",
)


def test_two_independent_fresh_streams_may_claim_escalation():
    assert judged_situation_brief(**BASE) == "publish_escalation"
    assert brief_may_claim_escalation(**BASE) is True
    kw = {**BASE, "claim": "deescalation"}
    assert judged_situation_brief(**kw) == "publish_deescalation"
    assert brief_may_claim_escalation(**kw) is False
    kw = {**BASE, "claim": "steady", "streams": ("news",)}
    assert judged_situation_brief(**kw) == "publish_steady"


def test_single_source_never_claims_escalation():
    for streams in (("news",), ("news", "news")):
        kw = {**BASE, "streams": streams}
        assert judged_situation_brief(**kw) == "refuse_single_stream"
        assert brief_may_claim_escalation(**kw) is False
    kw = {**BASE, "streams": ()}
    assert judged_situation_brief(**kw) == "refuse_no_signals"


def test_stale_or_unattributed_never_masquerades_as_realtime():
    kw = {**BASE, "fresh": False}
    assert judged_situation_brief(**kw) == "refuse_stale_escalation"
    assert brief_may_claim_escalation(**kw) is False
    kw = {**kw, "claim": "steady"}
    assert judged_situation_brief(**kw) == "publish_stale_labelled"
    kw = {**BASE, "sources_attributed": False}
    assert judged_situation_brief(**kw) == "refuse_unattributed"


def test_ai_brief_must_be_labelled_with_source_list():
    kw = {**BASE, "ai_labelled": False}
    assert judged_situation_brief(**kw) == "refuse_unlabelled_ai"
    kw = {**BASE, "source_list_present": False}
    assert judged_situation_brief(**kw) == "refuse_no_source_list"
    kw = {**BASE, "ai_generated": False, "ai_labelled": False,
          "source_list_present": False}
    assert judged_situation_brief(**kw) == "publish_escalation"


def test_garbage_never_publishes():
    for bad in ("news", None, 1, ("rumour",), ("news", 1), (True,)):
        assert judged_situation_brief(
            **{**BASE, "streams": bad}) is None
        assert brief_may_claim_escalation(
            **{**BASE, "streams": bad}) is False
    for bad in ("ESCALATION", "war", "", None, 1):
        assert judged_situation_brief(**{**BASE, "claim": bad}) is None
    for field in ("sources_attributed", "fresh", "ai_generated",
                  "ai_labelled", "source_list_present"):
        for bad in ("true", 1, None):
            assert judged_situation_brief(
                **{**BASE, field: bad}) is None
