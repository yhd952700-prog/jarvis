"""数据组5项薄切片测试（2026-12-23）：报表/告警/竞品/情报/问卷。

含跨 Space 负测与 fail-closed 负测；告警只产 payload 不外发；
竞品本模块不抓取、电商域拒绝；问卷 PII 脱敏+小样本抑制。
"""
import pytest

from src.data_ops import (
    anomaly_rules,
    competitor_watch,
    market_intel,
    report_render,
    survey_analysis,
)

# ---------- 报表生成 ----------

ROWS = [
    {"sku": "A", "qty": 2, "price": 10.0},
    {"sku": "B", "qty": 3, "price": 20.0},
    {"sku": "=cmd", "qty": 1, "price": 5.0},
]


def test_report_markdown_and_summary():
    out = report_render.render_report(
        space_id="s1", title="周报", rows=ROWS,
        columns=["sku", "qty", "price"], fmt="markdown")
    assert out["space_id"] == "s1" and out["row_count"] == 3
    assert "| sku | qty | price |" in out["content"]
    assert out["summary"]["qty"] == {
        "count": 3, "sum": 6.0, "avg": 2.0, "min": 1.0, "max": 3.0}
    assert "sku" not in out["summary"]


def test_report_csv_formula_injection_escaped():
    out = report_render.render_report(
        space_id="s1", title="t", rows=ROWS,
        columns=["sku", "qty"], fmt="csv")
    assert "'=cmd" in out["content"]
    assert "\n=cmd" not in out["content"]


def test_report_html_escaped_and_fail_closed():
    out = report_render.render_report(
        space_id="s1", title="<b>x</b>",
        rows=[{"a": "<script>"}], columns=["a"], fmt="html")
    assert "<script>" not in out["content"]
    assert "&lt;script&gt;" in out["content"]
    with pytest.raises(report_render.ReportError):
        report_render.render_report(
            space_id="", title="t", rows=ROWS, columns=["sku"])
    with pytest.raises(report_render.ReportError):
        report_render.render_report(
            space_id="s1", title="t", rows=ROWS, columns=["nope"])
    with pytest.raises(report_render.ReportError):
        report_render.render_report(
            space_id="s1", title="t", rows=ROWS,
            columns=["sku"], fmt="pdf")


# ---------- 异常告警 ----------

def test_anomaly_threshold_and_cooldown(tmp_path):
    path = tmp_path / "alerts.json"
    rule = {"metric": "error_rate", "op": ">", "threshold": 0.05,
            "cooldown_s": 3600}
    fired = anomaly_rules.evaluate(
        space_id="s1", rules=[rule],
        series={"error_rate": [0.01, 0.09]}, now=1000.0, path=path)
    assert len(fired) == 1
    assert fired[0]["metric"] == "error_rate"
    assert fired[0]["external_send"] is False
    # 冷却期内同规则不重复产出
    again = anomaly_rules.evaluate(
        space_id="s1", rules=[rule],
        series={"error_rate": [0.2]}, now=2000.0, path=path)
    assert again == []
    # 冷却期后可再产出；另一 Space 不受 s1 冷却影响
    later = anomaly_rules.evaluate(
        space_id="s1", rules=[rule],
        series={"error_rate": [0.2]}, now=1000.0 + 3601, path=path)
    assert len(later) == 1
    other = anomaly_rules.evaluate(
        space_id="s2", rules=[rule],
        series={"error_rate": [0.2]}, now=2000.0, path=path)
    assert len(other) == 1


def test_anomaly_zscore_and_fail_closed(tmp_path):
    path = tmp_path / "a.json"
    fired = anomaly_rules.evaluate(
        space_id="s1",
        rules=[{"metric": "m", "op": "zscore", "threshold": 2.0}],
        series={"m": [10, 10, 10, 10, 10, 100]},
        now=1.0, path=path)
    assert len(fired) == 1 and fired[0]["value"] == 100
    quiet = anomaly_rules.evaluate(
        space_id="s1",
        rules=[{"metric": "m", "op": "zscore", "threshold": 2.0}],
        series={"m": [10, 11, 9, 10]}, now=2.0, path=path)
    assert quiet == []
    with pytest.raises(anomaly_rules.AnomalyError):
        anomaly_rules.evaluate(
            space_id="", rules=[], series={}, path=path)
    with pytest.raises(anomaly_rules.AnomalyError):
        anomaly_rules.evaluate(
            space_id="s1",
            rules=[{"metric": "m", "op": "eval", "threshold": 1}],
            series={"m": [1]}, path=path)
    with pytest.raises(anomaly_rules.AnomalyError):
        anomaly_rules.evaluate(
            space_id="s1",
            rules=[{"metric": "m", "op": ">", "threshold": "x"}],
            series={"m": [1]}, path=path)


# ---------- 竞品监控 ----------

def test_competitor_watch_diff_and_space_isolation(tmp_path):
    path = tmp_path / "watch.json"
    w = competitor_watch.add_watch(
        space_id="s1", name="对手官网",
        url="https://example.com/pricing", path=path)
    assert competitor_watch.list_watches(
        space_id="s2", path=path) == []
    first = competitor_watch.record_snapshot(
        w["id"], space_id="s1", text="Plan A $10\nPlan B $20",
        path=path)
    assert first["changed"] is True and first["first"] is True
    same = competitor_watch.record_snapshot(
        w["id"], space_id="s1", text="Plan A $10\nPlan B $20",
        path=path)
    assert same["changed"] is False
    diff = competitor_watch.record_snapshot(
        w["id"], space_id="s1", text="Plan A $12\nPlan B $20",
        path=path)
    assert diff["changed"] is True
    assert diff["added_lines"] == ["Plan A $12"]
    assert diff["removed_lines"] == ["Plan A $10"]
    # 跨 Space 记录/删除按不存在
    with pytest.raises(competitor_watch.WatchError):
        competitor_watch.record_snapshot(
            w["id"], space_id="s2", text="x", path=path)
    with pytest.raises(competitor_watch.WatchError):
        competitor_watch.delete_watch(w["id"], space_id="s2", path=path)
    competitor_watch.delete_watch(w["id"], space_id="s1", path=path)
    assert competitor_watch.list_watches(space_id="s1", path=path) == []


def test_competitor_watch_rejects_ecommerce_and_bad_urls(tmp_path):
    path = tmp_path / "w.json"
    for url in ("https://www.amazon.com/dp/x",
                "https://item.taobao.com/item.htm?id=1",
                "https://shopee.sg/product/1",
                "http://example.com/", "file:///etc/passwd",
                "https://user:pw@example.com/",
                "https://127.0.0.1/admin",
                "https://169.254.169.254/latest"):
        with pytest.raises(competitor_watch.WatchError):
            competitor_watch.add_watch(
                space_id="s1", name="x", url=url, path=path)
    with pytest.raises(competitor_watch.WatchError):
        competitor_watch.add_watch(
            space_id="", name="x",
            url="https://example.com/", path=path)


# ---------- 市场情报 ----------

ENTRIES = [
    {"title": "AI 芯片涨价", "url": "https://a.example/1",
     "source": "feed-a", "summary": "GPU 价格上行"},
    {"title": "AI芯片涨价 ", "url": "https://b.example/2",
     "source": "feed-b", "summary": "重复报道"},
    {"title": "新能源补贴新政", "url": "https://a.example/3",
     "source": "feed-a", "summary": "政策发布"},
    {"title": "无链接条目", "url": "", "source": "feed-c",
     "summary": ""},
]


def test_market_intel_dedupe_topics_digest():
    out = market_intel.build_digest(
        space_id="s1", entries=ENTRIES,
        topics={"芯片": ["芯片", "GPU"], "政策": ["补贴", "政策"]})
    assert out["space_id"] == "s1"
    assert out["total_in"] == 4 and out["kept"] == 3
    assert out["duplicates_dropped"] == 1
    by_title = {i["title"].strip(): i for i in out["items"]}
    assert by_title["AI 芯片涨价"]["topics"] == ["芯片"]
    assert by_title["新能源补贴新政"]["topics"] == ["政策"]
    # 来源归属保留（证据链口径）
    assert by_title["AI 芯片涨价"]["source"] == "feed-a"
    assert "AI 芯片涨价" in out["digest_markdown"]


def test_market_intel_fail_closed_and_caps():
    with pytest.raises(market_intel.MarketIntelError):
        market_intel.build_digest(space_id="", entries=ENTRIES)
    out = market_intel.build_digest(
        space_id="s1", entries=ENTRIES, limit=1)
    assert out["kept"] == 1
    # 跨 Space 条目混入即丢弃计数，不进摘要
    mixed = ENTRIES + [{"title": "他空间", "url": "https://x.example/9",
                        "source": "f", "space_id": "s2"}]
    out2 = market_intel.build_digest(space_id="s1", entries=mixed)
    assert out2["foreign_dropped"] == 1
    assert all(i["title"] != "他空间" for i in out2["items"])


# ---------- 问卷分析 ----------

RESPONSES = [
    {"q1": "满意", "q2": 5, "q3": "联系我 a@b.com 或 13812345678"},
    {"q1": "满意", "q2": 4, "q3": "很好"},
    {"q1": "一般", "q2": 3, "q3": ""},
    {"q1": "满意", "q2": 5, "q3": "希望更快"},
]
QUESTIONS = [
    {"id": "q1", "type": "choice", "options": ["满意", "一般", "不满"]},
    {"id": "q2", "type": "scale", "min": 1, "max": 5},
    {"id": "q3", "type": "text"},
]


def test_survey_analysis_counts_scale_text_pii():
    out = survey_analysis.analyze(
        space_id="s1", questions=QUESTIONS, responses=RESPONSES)
    assert out["space_id"] == "s1" and out["response_count"] == 4
    q1 = out["questions"]["q1"]
    assert q1["counts"] == {"满意": 3, "一般": 1, "不满": 0}
    assert q1["percents"]["满意"] == 75.0
    q2 = out["questions"]["q2"]
    assert q2["mean"] == 4.25 and q2["median"] == 4.5
    q3 = out["questions"]["q3"]
    assert q3["answered"] == 3
    joined = " ".join(q3["samples"])
    assert "a@b.com" not in joined and "13812345678" not in joined
    assert "[已脱敏]" in joined


def test_survey_small_sample_suppression_and_fail_closed():
    out = survey_analysis.analyze(
        space_id="s1", questions=QUESTIONS,
        responses=RESPONSES[:2], min_sample=3)
    assert out["questions"]["q1"]["suppressed"] is True
    assert "counts" not in out["questions"]["q1"]
    with pytest.raises(survey_analysis.SurveyError):
        survey_analysis.analyze(
            space_id="", questions=QUESTIONS, responses=RESPONSES)
    with pytest.raises(survey_analysis.SurveyError):
        survey_analysis.analyze(
            space_id="s1",
            questions=[{"id": "q", "type": "eval"}],
            responses=[])
    # 量表越界值不计入统计、计数明示
    out2 = survey_analysis.analyze(
        space_id="s1", questions=QUESTIONS,
        responses=[{"q2": 99}, {"q2": 3}, {"q2": 4}, {"q2": 5}])
    assert out2["questions"]["q2"]["invalid"] == 1
    assert out2["questions"]["q2"]["count"] == 3
