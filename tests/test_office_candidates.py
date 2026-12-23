"""办公组6项薄切片测试（2026-12-23）：排期/会议纪要适配/文档评论/
电子签台账/发票标注字段/名片 vCard。存量权威不重造，Space 隔离负测。"""
from datetime import datetime, timedelta, timezone

import pytest

from src.office.scheduling import find_conflicts, find_free_slots
from src.office.meeting_minutes import align_transcript, minutes_input
from src.office.doc_comments import DocCommentStore
from src.office.esign import ESignStore
from src.office.invoice_fields import parse_invoice_fields
from src.office.business_card import parse_business_card_text, parse_vcard, to_vcard

UTC = timezone.utc
T0 = datetime(2026, 12, 24, 9, 0, tzinfo=UTC)


def _ev(start_h, end_h, space="s1", title="会"):
    return {"id": f"e{start_h}", "title": title, "account_id": space,
            "start": T0 + timedelta(hours=start_h),
            "end": T0 + timedelta(hours=end_h)}


# ---- 排期 ----
def test_conflict_overlap_and_adjacent_ok():
    evs = [_ev(0, 1)]
    assert len(find_conflicts(evs, T0 + timedelta(minutes=30),
                              T0 + timedelta(hours=2), space_id="s1")) == 1
    assert find_conflicts(evs, T0 + timedelta(hours=1),
                          T0 + timedelta(hours=2), space_id="s1") == []


def test_conflict_buffer_and_cross_space_invisible():
    evs = [_ev(0, 1), _ev(2, 3, space="s2", title="他空间秘密会")]
    got = find_conflicts(evs, T0 + timedelta(hours=1, minutes=10),
                         T0 + timedelta(hours=2), space_id="s1",
                         buffer_minutes=15)
    assert [c["title"] for c in got] == ["会"]
    # 跨 Space 事件不冲突也不泄漏标题
    got2 = find_conflicts(evs, T0 + timedelta(hours=2),
                          T0 + timedelta(hours=3), space_id="s1")
    assert got2 == []


def test_scheduling_fail_closed():
    with pytest.raises(ValueError):
        find_conflicts([], T0.replace(tzinfo=None), T0, space_id="s1")
    with pytest.raises(ValueError):
        find_conflicts([], T0, T0, space_id="s1")
    with pytest.raises(ValueError):
        find_conflicts([], T0, T0 + timedelta(hours=1), space_id="")
    with pytest.raises(ValueError):
        find_free_slots([], T0, T0 + timedelta(hours=1), space_id="s1",
                        duration_minutes=0)


def test_free_slots_skip_busy_and_buffer():
    evs = [_ev(0, 1)]
    slots = find_free_slots(evs, T0, T0 + timedelta(hours=3), space_id="s1",
                            duration_minutes=60, buffer_minutes=30,
                            step_minutes=30)
    assert slots[0][0] == T0 + timedelta(hours=1, minutes=30)
    assert all(s[1] - s[0] == timedelta(hours=1) for s in slots)


# ---- 会议纪要适配（抽取仍归 general-meeting-notes skill）----
def test_align_by_max_overlap_and_unknown():
    segs = [{"start": 0.0, "end": 4.0, "text": "决定下周发布"},
            {"start": 4.0, "end": 6.0, "text": "我负责联调"},
            {"start": 20.0, "end": 22.0, "text": "无人轮次段"}]
    turns = [{"start": 0.0, "end": 3.0, "speaker": 0},
             {"start": 3.0, "end": 6.0, "speaker": 1}]
    out = align_transcript(segs, turns, space_id="s1",
                           speaker_names={0: "李明"})
    assert [t["speaker"] for t in out["transcript"]] == \
        ["李明", "说话人#1", "未知说话人"]
    assert out["unknown_speaker_count"] == 1
    assert out["needs_review"] is True
    assert "未知说话人" not in out["attendees"]


def test_align_segment_speaker_wins_and_bad_segment_rejected():
    out = align_transcript(
        [{"start": 0, "end": 1, "text": "hi", "speaker": 2}], [],
        space_id="s1")
    assert out["transcript"][0]["speaker"] == "说话人#2"
    with pytest.raises(ValueError):
        align_transcript([{"start": 5, "end": 1, "text": "x"}], [],
                         space_id="s1")
    with pytest.raises(ValueError):
        align_transcript([], [], space_id="")


def test_minutes_input_shape_for_skill():
    inp = minutes_input("周会", "2026-12-24",
                        [{"start": 0, "end": 1, "text": "决定发布",
                          "speaker": 0}], [], space_id="s1")
    assert inp["title"] == "周会" and inp["attendees"] == ["说话人#0"]
    assert inp["transcript"] == [{"speaker": "说话人#0", "text": "决定发布"}]


# ---- 文档评论 ----
def test_doc_comments_space_isolation_and_thread(tmp_path):
    store = DocCommentStore(tmp_path / "c.db")
    a = store.add("s1", "doc1", "李明", "这段要改",
                  anchor={"page": 2, "quote": "原文", "start_offset": 3,
                          "end_offset": 5})
    b = store.add("s1", "doc1", "王芳", "同意", parent_id=a["id"])
    assert b["parent_id"] == a["id"]
    assert len(store.list("s1", "doc1")) == 2
    assert store.list("s2", "doc1") == []
    assert store.get("s2", a["id"]) is None
    assert store.resolve("s2", a["id"], "王芳") is False
    assert store.resolve("s1", a["id"], "王芳") is True
    assert store.get("s1", a["id"])["resolved"] is True
    assert store.delete("s2", b["id"]) is False


def test_doc_comments_fail_closed(tmp_path):
    store = DocCommentStore(tmp_path / "c.db")
    with pytest.raises(ValueError):
        store.add("", "doc1", "李明", "x")
    with pytest.raises(ValueError):
        store.add("s1", "doc1", "李明", "  ")
    with pytest.raises(ValueError):
        store.add("s1", "doc1", "李明", "x", anchor={"page": 0})
    with pytest.raises(ValueError):
        store.add("s1", "doc1", "李明", "x",
                  anchor={"start_offset": 9, "end_offset": 3})
    other = store.add("s2", "doc1", "王芳", "他空间")
    with pytest.raises(ValueError):  # 跨 Space 父评论不可挂
        store.add("s1", "doc1", "李明", "x", parent_id=other["id"])


# ---- 电子签台账（不发送、不自批、不宣称法律签署）----
def _esign(tmp_path):
    store = ESignStore(tmp_path / "e.db")
    rec = store.create("s1", "供货合同", document_bytes=b"contract-v1",
                       signer_name="张三", signer_contact="z@example.com",
                       created_by="李明")
    return store, rec


def test_esign_happy_path_record_only(tmp_path):
    store, rec = _esign(tmp_path)
    assert rec["status"] == "draft" and len(rec["document_sha256"]) == 64
    assert rec["sent_externally"] is False and rec["legally_signed"] is False
    store.request_approval("s1", rec["id"], requested_by="李明")
    store.record_approval("s1", rec["id"], approver="Hughes",
                          approval_ref="appr-1")
    sent = store.record_external_send("s1", rec["id"], actor="李明")
    assert sent["status"] == "send_recorded"
    assert sent["sent_externally"] is False  # 本模块没有发送通道，如实标注
    done = store.record_signature("s1", rec["id"], signer_name="张三",
                                  evidence_ref="provider-evidence-9")
    assert done["status"] == "signature_recorded"
    assert done["legally_signed"] is False


def test_esign_no_self_approve_no_skip_gate(tmp_path):
    store, rec = _esign(tmp_path)
    with pytest.raises(ValueError):  # 未审批不得记发送
        store.record_external_send("s1", rec["id"], actor="李明")
    store.request_approval("s1", rec["id"], requested_by="李明")
    with pytest.raises(ValueError):  # 不自批
        store.record_approval("s1", rec["id"], approver="李明",
                              approval_ref="appr-x")
    with pytest.raises(ValueError):  # 审批引用必填（外部审批权威）
        store.record_approval("s1", rec["id"], approver="Hughes",
                              approval_ref="")
    with pytest.raises(ValueError):  # 未发送不得记签署
        store.record_signature("s1", rec["id"], signer_name="张三",
                               evidence_ref="ev")


def test_esign_space_isolation_and_signer_match(tmp_path):
    store, rec = _esign(tmp_path)
    assert store.get("s2", rec["id"]) is None
    assert store.list("s2") == []
    with pytest.raises(ValueError):
        store.request_approval("s2", rec["id"], requested_by="王芳")
    store.request_approval("s1", rec["id"], requested_by="李明")
    store.record_approval("s1", rec["id"], approver="Hughes",
                          approval_ref="appr-1")
    store.record_external_send("s1", rec["id"], actor="李明")
    with pytest.raises(ValueError):  # 签署人不符
        store.record_signature("s1", rec["id"], signer_name="李四",
                               evidence_ref="ev")


# ---- 发票标注字段（OCR 与金额选取仍归 ocr/ledger 权威）----
INVOICE = """电子发票
发票代码：044001900111
发票号码：12345678
购买方名称：鎏灏国际贸易有限公司
购买方纳税人识别号：91440300MA5XXXXXX1
销售方名称：深圳某科技有限公司
销售方纳税人识别号：91440300MA5YYYYYY2
金额（不含税）：¥1,000.00
税率：6%
税额：¥60.00
价税合计：¥1,060.00
"""


def test_invoice_fields_and_validation_ok():
    out = parse_invoice_fields(INVOICE)
    assert out["invoice_number"] == "12345678"
    assert out["seller_name"] == "深圳某科技有限公司"
    assert out["subtotal_cents"] == 100000 and out["tax_cents"] == 6000
    assert out["total_cents"] == 106000 and out["warnings"] == []
    assert out["needs_review"] is True and out["auto_booked"] is False


def test_invoice_mismatch_warns_not_fabricates():
    out = parse_invoice_fields(INVOICE.replace("1,060.00", "1,200.00"))
    assert any("不一致" in w for w in out["warnings"])
    assert out["total_cents"] == 120000  # 原样保留待人工核，不改数


def test_invoice_empty_rejected_and_missing_fields_none():
    with pytest.raises(ValueError):
        parse_invoice_fields("   ")
    out = parse_invoice_fields("一张收据 合计 12.00")
    assert out["invoice_number"] is None and out["total_cents"] is None


# ---- 名片（只解析 OCR 文本，不假 OCR、不入库）----
CARD = """张三
深圳某科技有限公司
销售经理
手机：138 0013 8000
邮箱：zhangsan@example.com
网址：https://example.com
地址：深圳市南山区科技园路1号
"""


def test_business_card_parse_and_vcard_roundtrip():
    card = parse_business_card_text(CARD)
    assert card["name"] == "张三"
    assert card["org"] == "深圳某科技有限公司"
    assert card["title"] == "销售经理"
    assert card["emails"] == ["zhangsan@example.com"]
    assert card["phones"] and "138" in card["phones"][0]
    assert card["needs_review"] is True and card["saved"] is False
    vcf = to_vcard(card)
    assert vcf.startswith("BEGIN:VCARD") and "FN:张三" in vcf
    back = parse_vcard(vcf)
    assert back["name"] == "张三" and back["org"] == card["org"]
    assert back["emails"] == card["emails"]


def test_business_card_fail_closed():
    with pytest.raises(ValueError):
        parse_business_card_text("")
    with pytest.raises(ValueError):
        to_vcard({"name": ""})
    with pytest.raises(ValueError):
        parse_vcard("not a vcard")
    card = parse_business_card_text("13800138000")
    assert card["name"] is None
    assert any("姓名" in w for w in card["warnings"])
