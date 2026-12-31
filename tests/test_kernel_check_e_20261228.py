"""kernel-check-e: encoded secret / filler / garbage-prefix shapes."""
from src.common import kernel_value as k

S = "sk-" + "a" * 24
ENC = ("%73k-" + "a" * 24, "sk&#45;" + "a" * 24,
       "sk\u2010" + "a" * 24, "\\u0073k-" + "a" * 24)
FILLER = "\u3164\u2800\ufffc"


def test_encoded_secret_never_echoes():
    for v in ENC:
        assert k.safe_text(v) == "invalid", v
        assert k.enforcement_text_echo(v, 200, "FB") == "FB", v
        assert not k._reason_ok(v), v
    assert k.safe_text("fish & chips") == "fish & chips"
    assert k.safe_text("100% coverage") == "100% coverage"
    assert k._reason_ok("café 审计 ok")


def test_filler_invisible_text_refused():
    assert k.safe_text(FILLER) == "invalid"
    assert k.safe_text("\u3164hello") == "invalid"
    assert k.enforcement_text_echo(FILLER, 200, "FB") == "FB"
    assert not k._reason_ok(FILLER)
    assert not k._var_name_ok("_x\u3164")
    cls = type("Foo\u3164", (), {})
    assert k.target_class_name_or_none(cls) is None
    assert k.safe_text("café") == "café"


def test_garbage_prefix_hides_no_real_entry():
    class E:
        def __init__(s, n):
            s.name = n; s.accessor = lambda: 1; s.reason = "ok"
    rows = [E("bad;" + str(i)) for i in range(5000)] + [E("audit")]
    assert [e.name for e in k.judged_entries(rows)] == ["audit"]


def test_garbage_prefix_hides_no_enforced_action():
    acts = ["bad;" + str(i) for i in range(300)] + ["capability.retire"]
    assert k.judged_enforced_actions(acts) == ("capability.retire",)


def test_risk_rationale_encoded_or_filler_refused():
    class R:
        tier = "HIGH"; authority_changing = True; destructive = False
        rationale = ENC[0]
    assert k.judged_risk_row(R()) is None
    R.rationale = FILLER
    assert k.judged_risk_row(R()) is None
    R.rationale = "café rationale"
    assert k.judged_risk_row(R()) is not None
