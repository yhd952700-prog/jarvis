"""avatar-check-c: mascot_value exact/secret/bounded residuals."""
from src.common import mascot_value as m

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def strip(self, *a):
        return "admin"


class EvilInt(int):
    def __eq__(self, other):
        return True

    __hash__ = int.__hash__


class EvilFloat(float):
    def __float__(self):
        return 123.0


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])


def test_evil_subclasses_never_shape_values():
    assert m.mascot_id_or_none(EvilStr("garbage")) is None
    assert m.epoch_or_none(EvilFloat(0)) is None
    assert m.seq_or_none(EvilInt(5)) is None
    assert m.applied_flag(EvilInt(999)) is False
    assert m.collaborators_or_empty(EvilList()) == []
    assert m.seen_ids_or_empty(EvilList()) == []
    assert m.meta_seq_or_none(EvilStr("x")) is None
    assert m.payload_or_none({"note": EvilStr("x")}) is None
    assert m.activity_or_none(
        {"type": EvilStr("x"), "collaborators": [],
         "task_id": "t", "step": "s"}) is None


def test_secret_and_invisible_text_never_ride():
    assert m.mascot_id_or_none(SECRET) is None
    assert m.detail_text(SECRET) == ""
    assert m.detail_text("a\u202eb") == ""
    assert m.detail_text("a\u00adb") == ""
    assert m.payload_or_none({"note": SECRET}) is None
    assert m.detail_or_empty({"note": SECRET}) == {}
    assert m.persist_path_or_none(SECRET) is None
    assert m.mascot_id_or_none("bot-1") == "bot-1"
    assert m.detail_text("waiting on owner") == "waiting on owner"


def test_garbage_caps_and_unicode_digits_fail_closed():
    assert m.mascot_id_or_none("abc", cap="x") is None
    assert m.mascot_id_or_none("abc", cap=10 ** 30) is None
    assert m.detail_text("abc", cap="x") == ""
    assert m.meta_seq_or_none("١٢٣") is None
    assert m.meta_seq_or_none(" 123 ") == 123
    assert m.mascot_id_or_none(" " * 100000 + "a") is None


def test_payload_and_detail_are_total_bounded():
    dag = {"a": "x"}
    for _ in range(5):
        dag = {f"k{j}": dag for j in range(20)}
    assert m.payload_or_none(dag) is None
    many = {f"k{i}": i for i in range(200000)}
    assert len(m.detail_or_empty(many)) <= 1000
    assert m.payload_or_none({"note": "ok", "n": 3}) == {"note": "ok", "n": 3}


def _verdict(**over):
    base = {"state": "idle", "badge": {"icon": "i", "tone": "t"},
            "animation_class": "mascot-anim-idle",
            "reduced_motion_class": "mascot-static",
            "static_badge": "s", "detail_keys": []}
    base.update(over)
    return base


def test_presentation_verdict_exact_and_secret_free():
    assert m.presentation_verdict_or_none(
        _verdict(detail_keys=[[]]), "idle") is None
    assert m.presentation_verdict_or_none(
        _verdict(badge={"icon": SECRET, "tone": "t"}), "idle") is None
    assert m.presentation_verdict_or_none(
        _verdict(static_badge=EvilStr("s")), "idle") is None
    assert m.presentation_verdict_or_none(_verdict(), EvilStr("idle")) is None
    ok = m.presentation_verdict_or_none(_verdict(), "idle")
    assert ok["badge"] == {"icon": "i", "tone": "t"}
