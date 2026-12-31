"""Actor-check-c guard: filler/QP/entity/injection shadow actors refuse."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

QP_SECRET = "=73k-" + "a" * 36


def test_filler_format_actor_never_rides():
    from src.common.actor_value import actor_is_human, judged_actor_or_none

    assert judged_actor_or_none("alice") == "alice"
    assert judged_actor_or_none("café") == "café"
    assert judged_actor_or_none("AT&T") == "AT&T"
    for bad in ("alice\u3164bob", "alice\u2800bob", "alice\ufffcbob",
                "alice\u17b4bob", "alice\ufe0fbob", "alice\u034f",
                "alice\u061c", "alice\u2060bob", "human\u3164",
                "\u3164human", "hu\u3164man"):
        assert judged_actor_or_none(bad) is None, repr(bad)
        assert actor_is_human(bad) is False, repr(bad)


def test_ideographic_dot_dash_fullwidth_second_actor_refused():
    from src.common.actor_value import (
        identity_text_or_empty, judged_actor_or_none)

    assert judged_actor_or_none("alice.bob") == "alice.bob"
    assert judged_actor_or_none("mary-ann") == "mary-ann"
    assert identity_text_or_empty("alice.bob") == "alice.bob"
    for bad in ("alice\u3002bob", "alice\u2010bob", "alice\u2212bob",
                "alice\u00b7bob", "alice\u30fbbob", "ａｌｉｃｅ",
                "alice\u2024bob", "human\u3002", "human\u2010"):
        assert judged_actor_or_none(bad) is None, repr(bad)
    for bad in ("alice\u3002bob", "alice\u2010bob", "alice\u2212bob",
                "alice\u00b7bob", "alice\u30fbbob"):
        assert identity_text_or_empty(bad) == "", repr(bad)
    # Fullwidth folds to the one identity on the text face.
    assert identity_text_or_empty("ａｌｉｃｅ") == "alice"


def test_qp_secret_and_qp_identity_never_ride():
    from src.common.actor_value import (
        identity_text_or_empty, judged_actor_or_none)

    assert judged_actor_or_none("a=b") == "a=b"
    assert identity_text_or_empty("a=b") == "a=b"
    for bad in (QP_SECRET, "sk=2D" + "a" * 36, "=61lice",
                "alice=26bob", "=68uman"):
        assert judged_actor_or_none(bad) is None, repr(bad)
        assert identity_text_or_empty(bad) == "", repr(bad)


def test_entity_injection_actor_never_rides():
    from src.common.actor_value import (
        identity_text_or_empty, judged_actor_or_none)

    assert identity_text_or_empty("fish & chips 100% coverage") == \
        "fish & chips 100% coverage"
    assert judged_actor_or_none("llama3:8b") == "llama3:8b"
    for bad in ("alice&copybob", "alice&ampbob", "alice;bob",
                "alice|bob", "alice,bob", "alice?bob", "alice#bob"):
        assert judged_actor_or_none(bad) is None, repr(bad)
        assert identity_text_or_empty(bad) == "", repr(bad)


def test_unicode_space_wrap_and_replacement_actor_refused():
    from src.common.actor_value import judged_actor_or_none

    assert judged_actor_or_none(" alice ") == "alice"
    assert judged_actor_or_none("\talice\t") == "alice"
    for bad in ("\u00a0alice\u00a0", "\u3000alice", "alice\u3000",
                "alice\ufffd", "\ufffdalice"):
        assert judged_actor_or_none(bad) is None, repr(bad)


def test_cloud_actor_delegates_actor_judgement():
    from src.common.cloud_value import judged_actor

    assert judged_actor("alice") == "alice"
    assert judged_actor("alice smith") == "alice smith"
    assert judged_actor("café") == "café"
    assert judged_actor("  alice  ") == "alice"
    for bad in ("alice\u3164bob", QP_SECRET, "alice&copybob",
                "alice\u3002bob", "alice;bob", "=61lice"):
        assert judged_actor(bad) is None, repr(bad)
