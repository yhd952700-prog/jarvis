from src.common.ocr_value import (
    judged_layout_analysis, layout_analysis_may_run)

GOOD = dict(
    block_labels=["SectionHeader", "Text", "Table"],
    reading_order=[0, 1, 2],
    table_html="<table><tr><th colspan=\"2\">a</th></tr>"
               "<tr><td rowspan=\"1\">b</td></tr></table>",
    weights_license="openrail_m_under_threshold",
    competes_with_datalab=False,
    model_pinned_local=True,
    auto_download=False,
    owner_approved_download=False,
    pages=12,
)


def test_good_layout_runs():
    assert judged_layout_analysis(**GOOD) == "run"
    assert layout_analysis_may_run(**GOOD)


def test_unregistered_label_and_bad_order_refused():
    assert judged_layout_analysis(
        **{**GOOD, "block_labels": ["Text", "Advertisement"]}
    ) == "refuse_unregistered_block_label"
    assert judged_layout_analysis(
        **{**GOOD, "reading_order": [0, 0, 2]}
    ) == "refuse_reading_order_not_total"
    assert judged_layout_analysis(
        **{**GOOD, "reading_order": [0, 2]}
    ) == "refuse_reading_order_not_total"


def test_table_html_whitelist():
    assert judged_layout_analysis(
        **{**GOOD, "table_html": "<table><tr><td>"
           "<script>alert(1)</script></td></tr></table>"}
    ) == "refuse_table_html_not_whitelisted"
    assert judged_layout_analysis(
        **{**GOOD, "table_html": "<table><tr>"
           "<td onclick=\"x()\">b</td></tr></table>"}
    ) == "refuse_table_html_not_whitelisted"
    assert judged_layout_analysis(
        **{**GOOD, "table_html": ""}
    ) == "run"


def test_weights_license_and_download_rules():
    assert judged_layout_analysis(
        **{**GOOD, "weights_license": "openrail_m_over_threshold"}
    ) == "refuse_weights_license"
    assert judged_layout_analysis(
        **{**GOOD, "weights_license": "apache_2_0_claimed_for_weights"}
    ) == "refuse_weights_license"
    assert judged_layout_analysis(
        **{**GOOD, "competes_with_datalab": True}
    ) == "refuse_weights_license"
    assert judged_layout_analysis(
        **{**GOOD, "auto_download": True}
    ) == "refuse_unapproved_model_download"
    assert judged_layout_analysis(
        **{**GOOD, "model_pinned_local": False}
    ) == "refuse_unpinned_model"
    assert judged_layout_analysis(
        **{**GOOD, "pages": 501}) == "refuse_page_count"


def test_garbage_none_never_runs():
    assert judged_layout_analysis(
        **{**GOOD, "pages": True}) is None
    assert judged_layout_analysis(
        **{**GOOD, "block_labels": "Text"}) is None
    assert judged_layout_analysis(
        **{**GOOD, "reading_order": [0, True, 2]}) is None
    assert not layout_analysis_may_run(
        **{**GOOD, "model_pinned_local": 1})
