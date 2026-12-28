"""metrics-check-f guards: residual exact/secret/consistency
shapes in metrics_value not judged by a-e/presentation-c."""
import math

from src.common import metrics_value as m

SECRET = "sk-" + "a" * 40


def _verdict(**kw):
    v = {"error": None, "status": "ok", "sample": 10,
         "trend": "stable", "confidence": "0.5",
         "historical_avg": "10", "projected": ["11"],
         "interval": [{"step": 1, "projected": "11",
                       "low": "9", "high": "13"}],
         "basis": "10 个时间点最小二乘趋势投影（forecast 单出口）；"
                  "区间=投影±1.96×残差σ 预测区间，下限钳 0"}
    v.update(kw)
    return v


def test_metric_error_parts_secret_and_refused():
    out = m.metric_error_parts(
        {"name": SECRET, "message": SECRET, "reason": SECRET},
        "agreement metrics core refused")
    assert SECRET not in str(out)
    out = m.metric_error_parts(
        {"message": "x\u202e" + SECRET}, "core refused")
    assert SECRET not in str(out)
    # garbage/secret/container refused never rides verbatim
    for refused in (SECRET, {"token": SECRET}, "x\u202e" + SECRET,
                    None, 42):
        out = m.metric_error_parts({}, refused)
        assert SECRET not in str(out)
        assert type(out["message"]) is str and out["message"]
    # legitimate refused text preserved
    out = m.metric_error_parts({}, "agreement metrics core refused")
    assert out["message"] == "agreement metrics core refused"


def test_metric_value_bounds_judged():
    assert m.metric_value_verdict_or_none(
        {"value": 0.5}, "x", 1.0) is None
    assert m.metric_value_verdict_or_none(
        {"value": -999}, float("nan"), 1.0) is None
    assert m.metric_value_verdict_or_none(
        {"value": 999}, 0.0, float("nan")) is None
    assert m.metric_value_verdict_or_none(
        {"value": 0.5}, 1.0, 0.0) is None

    class EvilFloat(float):
        def __lt__(self, other):
            return False

        def __gt__(self, other):
            return False

    assert m.metric_value_verdict_or_none(
        {"value": -999}, EvilFloat(0), 1.0) is None
    # legitimate bounds incl. open low (krippendorff) preserved
    assert m.metric_value_verdict_or_none(
        {"value": -5}, None, 1.0) == -5.0
    assert m.metric_value_verdict_or_none(
        {"value": 0.5}, -1, 1) == 0.5


def test_majority_label_count_judged():
    ok = {"code": 0, "confidence": 0.5}
    assert m.majority_verdict_or_none(ok, "x") is None
    assert m.majority_verdict_or_none(ok, True) is None
    assert m.majority_verdict_or_none(
        {"code": 5, "confidence": 0.5}, 5.5) is None
    assert m.majority_verdict_or_none(
        {"code": 10 ** 12, "confidence": 0.5}, 10 ** 18) is None
    assert m.majority_verdict_or_none(ok, 0) is None
    assert m.majority_verdict_or_none(ok, 3) == (0, 0.5)
    judged = m.majority_verdict_or_none(
        {"code": -1, "confidence": -0.0}, 3)
    assert judged == (-1, 0.0)
    assert math.copysign(1.0, judged[1]) == 1.0


def test_prf_consistency():
    assert m.prf_verdict_or_none(
        {"precision": 0, "recall": 0, "f1": 1}) is None
    assert m.prf_verdict_or_none(
        {"precision": 0.1, "recall": 0.1, "f1": 0.9}) is None
    assert m.prf_verdict_or_none(
        {"precision": 0, "recall": 0.5, "f1": 0.1}) is None
    # binary harmonic and macro mean both satisfy the bound
    assert m.prf_verdict_or_none(
        {"precision": 0.5, "recall": 0.5, "f1": 0.5}) is not None
    assert m.prf_verdict_or_none(
        {"precision": 0, "recall": 0, "f1": 0}) is not None
    assert m.prf_verdict_or_none(
        {"precision": 0.8, "recall": 0.4,
         "f1": 2 * 0.8 * 0.4 / 1.2}) is not None


def test_system_verdict_evil_label_and_canonical_text():
    class EvilStr(str):
        def __hash__(self):
            raise RuntimeError("evil hash")

        def __eq__(self, other):
            raise RuntimeError("evil eq")

    assert m.system_verdict_or_none(
        {"action": "raise_sample", "source": "cpu",
         "label": EvilStr("rss")}, "sample") is None
    for text in ("050", "5e1", "+50", "50.", "5_0",
                 "\u0665\u0660", ".5", "-0"):
        assert m.system_verdict_or_none(
            {"action": "ok", "value_text": text},
            "rss_total") is None, text
    # producer canonical forms preserved (JS String + 100.0 clamp)
    for text, value in (("25", 25.0), ("33.33333333333333", None),
                        ("100.0", 100.0), ("100", 100.0), ("0", 0.0),
                        ("1e-7", 1e-7), ("0.0001", 0.0001)):
        judged = m.system_verdict_or_none(
            {"action": "ok", "value_text": text}, "rss_total")
        assert judged is not None, text
        if value is not None:
            assert judged["value"] == value


def test_presentation_trend_and_interval_consistency():
    assert m.presentation_verdict_or_none(_verdict()) is not None
    assert m.presentation_verdict_or_none(
        _verdict(trend=None)) is not None
    for trend in ("暴涨", "sta\u00a0ble", "Stable", SECRET):
        assert m.presentation_verdict_or_none(
            _verdict(trend=trend)) is None, trend
    for low, high in (("-5", "13"), ("nan", "13"),
                      ("-inf", "13"), ("12", "13"),
                      ("9", "5")):
        assert m.presentation_verdict_or_none(_verdict(
            interval=[{"step": 1, "projected": "11",
                       "low": low, "high": high}])) is None
    # NaN projected: producer low is exactly 0
    assert m.presentation_verdict_or_none(_verdict(
        projected=["nan"],
        interval=[{"step": 1, "projected": "nan",
                   "low": "5", "high": "nan"}])) is None
    assert m.presentation_verdict_or_none(_verdict(
        projected=["nan"],
        interval=[{"step": 1, "projected": "nan",
                   "low": "0", "high": "nan"}])) is not None
    # negative projected: low clamped 0, high may stay negative
    assert m.presentation_verdict_or_none(_verdict(
        projected=["-100"],
        interval=[{"step": 1, "projected": "-100",
                   "low": "0", "high": "-99"}])) is not None


def test_rows_copy_and_decimal_digits():
    row = {"a": 1}
    out = m.rows_or_raise([row], "tasks")
    out[0]["a"] = 999
    assert row == {"a": 1}
    assert m._presentation_decimal("0.5", digits="x") is None
    assert m._presentation_decimal(
        "0.123456789012345", digits=10 ** 9) is None
    assert m._presentation_decimal("0.5", digits=4) == 0.5
