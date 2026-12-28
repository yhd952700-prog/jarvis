"""badge-check: presentation badge token shapes.

Badge icon/tone and animation classes are CSS-class tokens the
TS core emits as single lowercase hyphen tokens (dot/neutral,
mascot-anim-idle).  The judge accepted multiword spellings
(extra class injection when concatenated), upper/fullwidth
shadow spellings, punctuation/emoji/Chinese/colon/digit icons
and a bare mascot-anim- prefix; the state argument likewise
accepted fullwidth/upper/multiword shadows of the enum value.
"""
from src.common.mascot_value import presentation_verdict_or_none as verdict


def _verdict(**over):
    base = {"state": "idle", "badge": {"icon": "dot", "tone": "neutral"},
            "animation_class": "mascot-anim-idle",
            "reduced_motion_class": "mascot-static",
            "static_badge": "待命", "activity_badge": None,
            "detail_keys": []}
    base.update(over)
    return base


def _activity(**over):
    base = {"activity": "collaborating", "label_zh": "协作中",
            "icon": "people", "tone": "active",
            "animation_class": "mascot-anim-collaborating",
            "reduced_motion_class": "mascot-static",
            "static_badge": "协作中"}
    base.update(over)
    return base


def test_badge_icon_tone_are_single_class_tokens():
    assert verdict(_verdict(), "idle") is not None
    for icon in ("check mark", "CHECK", "ｃｈｅｃｋ", "check!",
                 "✅", "完成", "llama3:8b", "123", "check_mark",
                 "-check", "check-", "check--mark", "check mark"):
        assert verdict(
            _verdict(badge={"icon": icon, "tone": "neutral"}),
            "idle") is None, icon
    for tone in ("very good", "SUCCESS", "success?", "🟢", "成功"):
        assert verdict(
            _verdict(badge={"icon": "dot", "tone": tone}),
            "idle") is None, tone
    ok = verdict(_verdict(badge={"icon": "check-2", "tone": "very-good"}),
                 "idle")
    assert ok["badge"] == {"icon": "check-2", "tone": "very-good"}


def test_animation_class_is_single_class_token():
    for anim in ("mascot-anim-idle evil", "mascot-anim-IDLE",
                 "mascot-anim-idle!", "mascot-anim-",
                 "mascot-anim-waiting_input", "mascot-anim-ｉｄｌｅ",
                 "mascot-anim--idle", "mascot-anim-idle-"):
        assert verdict(_verdict(animation_class=anim), "idle") is None, anim
    assert verdict(
        _verdict(animation_class="mascot-anim-waiting-input"),
        "idle") is not None


def test_activity_badge_tokens_judge_like_main_badge():
    assert verdict(_verdict(activity_badge=_activity()),
                   "idle", collaborating=True) is not None
    for key, bad in (("icon", "people team"), ("icon", "PEOPLE"),
                     ("tone", "SUCCESS"), ("tone", "active!"),
                     ("animation_class", "mascot-anim-collab evil"),
                     ("animation_class", "mascot-anim-")):
        assert verdict(
            _verdict(activity_badge=_activity(**{key: bad})),
            "idle", collaborating=True) is None, (key, bad)


def test_state_is_enum_token_and_detail_keys_exact():
    for state in ("ｉｄｌｅ", "IDLE", "idle now", "idle!", "123"):
        assert verdict(_verdict(state=state), state) is None, state
    assert verdict(_verdict(state="waiting_for_input",
                            detail_keys=["waiting_prompt"]),
                   "waiting_for_input") is not None

    class EvilStr(str):
        def __eq__(self, other):
            return True

        __hash__ = str.__hash__

    assert verdict(_verdict(state="waiting_for_input",
                            detail_keys=[EvilStr("bogus")]),
                   "waiting_for_input") is None
