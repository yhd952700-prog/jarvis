"""A46 guard: phone-shaped integer *_text IPC facts survive params clean.

CI 52942131630 psutil real readings: total RAM bytes
17179869184 (11 digits, 1[3-9]...) read phone-shaped to the
labelled-text screen and total_text was dropped from judged
metric params, so the TS core refused its own producer.
"""
from src.common.metrics_value import judged_metric_params
from src.common.report_value import judged_report_params


def test_phone_shaped_integer_text_fact_kept():
    params = {"phase": "rss_total", "rss_text": "40894464",
              "total_text": "17179869184"}
    assert judged_metric_params(params) == params
    assert judged_report_params(params) == params


def test_labelled_and_phone_values_still_dropped():
    cleaned = judged_report_params({
        "note": "17179869184",
        "label_text": "password: hunter2",
        "total_text": "17179869184",
    })
    assert cleaned == {"total_text": "17179869184"}


def test_process_memory_percent_phone_shaped_total(monkeypatch):
    import sys
    import types

    from src.common.system_metrics import process_memory_percent
    fake = types.ModuleType("psutil")
    fake.virtual_memory = lambda: types.SimpleNamespace(
        percent=50.0, total=17179869184)
    fake.Process = lambda pid=None: types.SimpleNamespace(
        memory_info=lambda: types.SimpleNamespace(rss=8589934592))
    monkeypatch.setitem(sys.modules, "psutil", fake)
    assert process_memory_percent() == 50.0
