"""badge-check-c: animation suffix judges like an icon token.

The animation class was judged as one whole token, so a
reserved/leet suffix (mascot-anim-nu11 / -null / -global-legacy)
rode beside the canonical class while the same spelling as icon
or state was refused, because the whole prefixed token is not
itself a reserved spelling.  Shape-only contracts stay: a
verdict missing state/activity_badge (avatar-check-c/e) and a
divergent activity label_zh/static_badge pair (mascot-check-e)
remain tolerated.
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


def test_animation_suffix_judges_like_icon_token():
    assert verdict(_verdict(), "idle") is not None
    for anim in ("mascot-anim-nu11", "mascot-anim-null",
                 "mascot-anim-undefined", "mascot-anim-none",
                 "mascot-anim-global-legacy",
                 "mascot-anim-gl0bal-legacy"):
        assert verdict(_verdict(animation_class=anim), "idle") is None, anim
        assert verdict(
            _verdict(activity_badge=_activity(animation_class=anim)),
            "idle", collaborating=True) is None, anim
    assert verdict(
        _verdict(animation_class="mascot-anim-waiting-input"),
        "idle") is not None
    assert verdict(
        _verdict(activity_badge=_activity()), "idle",
        collaborating=True) is not None


def test_shape_only_contracts_stay_tolerated():
    for missing in ("state", "activity_badge"):
        tampered = _verdict()
        del tampered[missing]
        assert verdict(tampered, "idle") is not None, missing
    assert verdict(
        _verdict(activity_badge=_activity(static_badge="协作")),
        "idle", collaborating=True) is not None
