"""创作组候选一期：SEO 结构检查 + 社媒排期草稿队列 + 批量修图薄切片。

口径：纯本地确定性、Space 隔离 fail-closed；社媒只排期不发布，
发布恒走审批门（本模块无发布路径）；批量修图复用树内 Pillow 唯一权威。
"""
import io

import pytest
from PIL import Image

from src.ai import image_batch as ib
from src.ai import seo_check as seo
from src.ai import social_queue as sq

BODY = (
    "# Wholesale Skincare Guide\n\n"
    "Wholesale skincare sourcing helps buyers compare quality and price. "
    "A clear guide explains minimum orders, lead times and packaging. "
    "Buyers also check certificates before they place a first order.\n\n"
    "## Choosing a Supplier\n\n"
    "Compare samples from several suppliers. Ask about private label "
    "options and shipping terms. Wholesale skincare margins depend on "
    "repeat orders and steady quality control.\n"
)


def test_seo_report_structure_and_density(tmp_path):
    p = tmp_path / "seo.json"
    r = seo.analyze(space_id="s1", title="Wholesale Skincare Guide",
                    body=BODY, keywords=["wholesale skincare"],
                    meta_description="A practical wholesale skincare guide.",
                    path=p)
    assert r["engine"] == "seo-structure-v1"
    assert r["word_count"] > 40
    assert r["headings"]["h1"] == 1 and r["headings"]["h2"] == 1
    kw = r["keywords"][0]
    assert kw["count"] >= 3 and kw["density_pct"] > 0
    assert "keyword_stuffing" in {i["code"] for i in r["issues"]}
    assert kw["in_title"] is True and kw["in_first_paragraph"] is True
    assert r["readability"]["flesch"] is not None
    assert 0 <= r["score"] <= 100
    # 落盘报告按 Space 隔离
    assert len(seo.list_reports(space_id="s1", path=p)) == 1
    assert seo.list_reports(space_id="s2", path=p) == []


def test_seo_flags_missing_structure_and_rejects_no_space(tmp_path):
    p = tmp_path / "seo.json"
    r = seo.analyze(space_id="s1", title="x", body="short text only",
                    keywords=["absent phrase"], path=p)
    codes = {i["code"] for i in r["issues"]}
    assert "title_too_short" in codes
    assert "no_h1" in codes and "body_too_short" in codes
    assert "keyword_missing" in codes and "meta_missing" in codes
    assert r["score"] < 60
    with pytest.raises(seo.SeoError):
        seo.analyze(space_id="", title="t", body=BODY, path=p)
    with pytest.raises(seo.SeoError):
        seo.analyze(space_id="s1", title="t", body="  ", path=p)


def test_social_queue_schedules_but_never_publishes(tmp_path):
    p = tmp_path / "sq.json"
    d = sq.add_draft(space_id="s1", platform="instagram",
                     text="New arrivals are here",
                     scheduled_at="2026-12-25T09:00:00+08:00", path=p)
    assert d["status"] == "scheduled"
    # 到期只列出待审批，绝不自动发布/自动改状态
    due = sq.due_drafts(space_id="s1", now="2026-12-26T00:00:00+08:00",
                        path=p)
    assert [x["id"] for x in due] == [d["id"]]
    assert sq.list_drafts(space_id="s1", path=p)[0]["status"] == "scheduled"
    # 发布必须先过审批门：request_publish 只生成审批载荷
    payload = sq.request_publish(space_id="s1", draft_id=d["id"], path=p)
    assert payload["action"] == "social_publish"
    assert payload["requires_approval"] is True
    assert sq.list_drafts(space_id="s1", path=p)[0]["status"] == \
        "pending_approval"
    # 模块不存在直接发布入口
    assert not hasattr(sq, "publish")
    assert not hasattr(sq, "publish_draft")


def test_social_queue_isolation_and_validation(tmp_path):
    p = tmp_path / "sq.json"
    d = sq.add_draft(space_id="s1", platform="x", text="hello",
                     scheduled_at="2026-12-25T09:00:00+08:00", path=p)
    assert sq.list_drafts(space_id="s2", path=p) == []
    assert sq.cancel_draft(d["id"], space_id="s2", path=p) is False
    with pytest.raises(sq.SocialQueueError):
        sq.request_publish(space_id="s2", draft_id=d["id"], path=p)
    with pytest.raises(sq.SocialQueueError):
        sq.add_draft(space_id="", platform="x", text="hi",
                     scheduled_at="2026-12-25T09:00:00+08:00", path=p)
    with pytest.raises(sq.SocialQueueError):
        sq.add_draft(space_id="s1", platform="x", text="  ",
                     scheduled_at="2026-12-25T09:00:00+08:00", path=p)
    with pytest.raises(sq.SocialQueueError):
        sq.add_draft(space_id="s1", platform="x", text="hi",
                     scheduled_at="not-a-time", path=p)
    assert sq.cancel_draft(d["id"], space_id="s1", path=p) is True
    assert sq.list_drafts(space_id="s1", path=p)[0]["status"] == "cancelled"


def _png(w, h, color=(200, 30, 30)):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, format="PNG")
    return buf.getvalue()


def test_image_batch_convert_and_resize():
    out = ib.convert_batch(
        space_id="s1",
        images=[{"name": "a.png", "data": _png(800, 400)},
                {"name": "b.png", "data": _png(100, 100)}],
        target_format="JPEG", max_width=400, max_height=400)
    assert out["ok"] == 2 and out["failed"] == 0
    a, b = out["results"]
    assert a["format"] == "JPEG" and (a["width"], a["height"]) == (400, 200)
    assert (b["width"], b["height"]) == (100, 100)  # 不放大
    with Image.open(io.BytesIO(a["data"])) as im:
        assert im.format == "JPEG" and im.size == (400, 200)


def test_image_batch_fail_closed_per_item_and_space():
    out = ib.convert_batch(
        space_id="s1",
        images=[{"name": "bad.png", "data": b"not an image"},
                {"name": "ok.png", "data": _png(10, 10)}],
        target_format="WEBP")
    assert out["ok"] == 1 and out["failed"] == 1
    assert out["results"][0]["error"]
    with pytest.raises(ib.ImageBatchError):
        ib.convert_batch(space_id="", images=[], target_format="PNG")
    with pytest.raises(ib.ImageBatchError):
        ib.convert_batch(space_id="s1",
                         images=[{"name": "a.png", "data": _png(4, 4)}],
                         target_format="TIFF-EXOTIC")
