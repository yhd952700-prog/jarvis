from src.common.ocr_value import (
    judged_offline_ocr_batch, offline_ocr_batch_may_run)

GOOD = dict(engine_local=True, network_upload=False,
            space_id="space-1", file_count=12,
            ignore_areas=[(0.0, 0.0, 1.0, 0.05)],
            layout="multi_column", output="double_layer_pdf",
            source_is_pdf=True, confidence_reported=True,
            http_bind="loopback")


def test_good_batch_runs():
    assert judged_offline_ocr_batch(**GOOD) == "run"
    assert offline_ocr_batch_may_run(**GOOD)


def test_cloud_or_upload_refused():
    assert judged_offline_ocr_batch(
        **{**GOOD, "engine_local": False}) == "refuse_not_local"
    assert judged_offline_ocr_batch(
        **{**GOOD, "network_upload": True}) == "refuse_network_upload"


def test_unbounded_and_unbound_refused():
    assert judged_offline_ocr_batch(
        **{**GOOD, "space_id": ""}) == "refuse_no_space"
    assert judged_offline_ocr_batch(
        **{**GOOD, "file_count": 10001}) == "refuse_unbounded_batch"
    assert judged_offline_ocr_batch(
        **{**GOOD, "confidence_reported": False}
    ) == "refuse_no_confidence"


def test_ignore_area_and_output_rules():
    assert judged_offline_ocr_batch(
        **{**GOOD, "ignore_areas": [(0.5, 0.0, 0.4, 1.0)]}
    ) == "refuse_bad_ignore_area"
    assert judged_offline_ocr_batch(
        **{**GOOD, "source_is_pdf": False}
    ) == "refuse_double_layer_needs_pdf"
    assert judged_offline_ocr_batch(
        **{**GOOD, "layout": "scrambled"}) == "refuse_unknown_layout"
    assert judged_offline_ocr_batch(
        **{**GOOD, "http_bind": "0.0.0.0"}
    ) == "refuse_http_beyond_loopback"


def test_garbage_none_never_runs():
    assert judged_offline_ocr_batch(
        **{**GOOD, "file_count": True}) is None
    assert judged_offline_ocr_batch(
        **{**GOOD, "ignore_areas": "all"}) is None
    assert not offline_ocr_batch_may_run(
        **{**GOOD, "engine_local": 1})
