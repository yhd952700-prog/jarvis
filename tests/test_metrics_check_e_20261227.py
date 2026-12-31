"""metrics-check-e: exact/secret/bounded core shapes."""
from src.common import metrics_value as m

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *a, **k):
        return SECRET


class EvilFloat(float):
    def __float__(self):
        return 999.0


class EvilInt(int):
    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilDict(dict):
    def get(self, k, d=None):
        return {"oldest_inflight_age_seconds": 5,
                "failing": True}.get(k, d)


class EvilList(list):
    def __iter__(self):
        return iter([SECRET, "ok"])


def test_label_exact_secret_bidi():
    assert m.label(EvilStr("x")) == "unknown"
    assert m.label(SECRET) == "unknown"
    assert m.label("a\u202eb") == "unknown"
    assert m.label(" provider ") == "provider"
    assert m.label("hello", max_len=EvilInt(1)) == "hello"
    assert m.verdict_action_label(SECRET) == "unknown"


def test_numeric_exact():
    assert m.finite_or_none(EvilFloat(1.0)) is None
    assert m.duration_or_none(EvilFloat(1.0)) is None
    assert m.count_or_zero(EvilFloat(1.0)) == 0.0
    assert m.status_code_or_none(EvilInt(9999)) is None
    assert m.status_code_or_none(200) == 200
    assert m.counter_or_zero(EvilInt(10 ** 20)) == 0
    assert m.audit_count_or_none(EvilInt(5)) is None
    assert m.finite_or_none(1.5) == 1.5


def test_containers_exact_bounded():
    assert m.audit_health(EvilDict()) == (0.0, 0.0)
    assert m.audit_health({"oldest_inflight_age_seconds": 5,
                           "failing": True}) == (5.0, 1.0)
    assert m.groups_or_empty(EvilList()) == []
    assert len(m.groups_or_empty(
        ["g%d" % i for i in range(100000)])) <= 1000
    assert m.groups_or_empty(["a", SECRET, "b"]) == ["a", "b"]
    try:
        m.rows_or_raise([{}] * 100001, "x")
        raise AssertionError("unbounded rows accepted")
    except ValueError:
        pass
    assert m.rows_or_raise([{"a": 1}, "x"], "x") == [{"a": 1}]


def test_text_and_mapping():
    assert m.text_or_empty(EvilStr("x")) == ""
    assert m.text_or_empty("hello") == "hello"
    assert m.text_or_empty("x" * 1000001) == ""
    src = {"note": SECRET, "api_key": "v", "n": 3,
           "nested": {"token": SECRET, "ok": 1}}
    cleaned = m.mapping_or_empty(src)
    assert cleaned is not src
    assert SECRET not in repr(cleaned)
    assert cleaned.get("n") == 3
    assert m.mapping_or_empty(EvilDict()) == {}


def test_evaluation_confidence_evil():
    from src.evaluation.metrics import MetricResult, MetricCategory
    r = MetricResult("acc", MetricCategory.TEXT_GENERATION,
                     0.5, confidence=EvilFloat(0.5))
    assert r.confidence == 0.0
    r2 = MetricResult(SECRET, MetricCategory.TEXT_GENERATION, 0.5)
    assert SECRET not in repr(r2)
