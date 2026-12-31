"""通用外部请求处理面测试（能力扩展第二轮分片C）。

核心是通用能力：外部请求登记（粘贴/转发文本）→ 目录匹配（可配置，
匹配不上如实标未匹配）→ 草稿（定价经可配置适配器，破毛利底线标红
并拦截审批）→ 跟进提醒 → 发送只建审批、批准也只标待发送、绝不真发。
贸易只是第一个配置 profile：目录与定价口径经技能层适配器接入
（skills/trade-sourcing/scripts/request_pricing.py 复用 quote.py 唯一
价格真相），核心代码不硬编码贸易逻辑。

5 封模拟询盘跑通：识别/报价与口径一致/破底线拦截/跟进到期/
未批准绝不发出；外加 Space 负测与模板草稿诚实分档。
"""
from __future__ import annotations

import importlib.util
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TRADE_ADAPTER = "skills/trade-sourcing/scripts/request_pricing.py"

# 公开快照有意排除 skills/trade-*（外贸业务技能不随开源仓发布），
# 本套件的定价真相经 trade-sourcing 适配器接入（quote.py 唯一价格
# 真相）。适配器整目录缺席 = 快照形态：只 skip 真依赖适配器的用例
# （er 夹具，写明原因；与 test_trade_skills 同口径），不依赖适配器
# 的通用面用例照常真跑；目录在而文件缺 = 仓内真损坏，不 skip、
# 照常真红。核心 fail-closed 语义（坏适配器路径拒绝配置）不因
# skip 改变，仍由产品代码保证。
TRADE_SKILL_PRESENT = (ROOT / "skills/trade-sourcing").is_dir()

# 模拟目录（配置数据，非核心硬编码）：成本为模拟 1688 价。
CATALOG = [
    {"sku": "CUSHION-01", "name": "Cushion Foundation",
     "keywords": ["cushion foundation", "cushion"],
     "supplier": "sim-supplier-a", "unit_cost": "1.39", "moq": 100,
     "unit": "pc", "flags": []},
    {"sku": "HANDCREAM-01", "name": "Hand Cream",
     "keywords": ["hand cream"],
     "supplier": "sim-supplier-b", "unit_cost": "0.068", "moq": 500,
     "unit": "pc", "flags": []},
    {"sku": "SUNSCREEN-01", "name": "Sunscreen",
     "keywords": ["sunscreen"],
     "supplier": "sim-supplier-c", "unit_cost": "0.80", "moq": 100,
     "unit": "pc", "flags": ["unquotable"]},
]


def _quote_module():
    spec = importlib.util.spec_from_file_location(
        "trade_quote", ROOT / "skills/trade-sourcing/scripts/quote.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def store(tmp_path):
    return tmp_path / "external-requests.json"


@pytest.fixture()
def er(store):
    if not TRADE_SKILL_PRESENT:
        pytest.skip(
            "skills/trade-sourcing excluded from this snapshot "
            "(trade skills are not shipped in the public "
            "repository); pricing adapter unavailable")
    from src.ai import external_requests as mod

    mod.configure_profile(
        space_id="sp-trade", name="贸易询盘（配置 profile）",
        catalog=CATALOG, pricing_adapter=TRADE_ADAPTER,
        floor_margin="0.25", followup_days=3, path=store)
    return mod


INQ1 = """From: Alice Tan <alice@example.com>
Company: Tan Beauty Sdn Bhd
Subject: Cushion foundation inquiry

Hi, we are interested in your cushion foundation.
Please quote 500 pcs EXW. Our target price is USD 3.20/pc.
"""

INQ2 = """Hello, please send your best price for hand cream,
quantity 500 pcs. Shipping to Singapore.
— Bob, bob@example.sg
"""

INQ3 = """Hi, we want 200 pcs cushion foundation at USD 1.50/pc.
Can you match this price? Carol <carol@example.com>
"""

INQ4 = """Dear team, do you supply electric toothbrush heads?
We need 1000 pcs. Dave <dave@example.com>
"""

INQ5 = """From: Erin <erin@example.com>
Please quote cushion foundation 1000 pcs and hand cream 2000 pcs.
"""


def test_five_simulated_inquiries_end_to_end(er, store):
    quote = _quote_module()
    now = 1_700_000_000.0

    # 1) 识别 + 报价与 quote 口径逐项一致
    r1 = er.register_request(space_id="sp-trade", raw_text=INQ1,
                             source="paste", now=now, path=store)
    assert r1["status"] == "drafted"
    assert r1["contact"]["email"] == "alice@example.com"
    assert r1["contact"]["company"] == "Tan Beauty Sdn Bhd"
    line = r1["lines"][0]
    assert line["sku"] == "CUSHION-01" and line["qty"] == 500
    expected = quote.quote_offers(
        "cushion", [{"supplier": "sim-supplier-a",
                     "product": "Cushion Foundation",
                     "cost_usd": "1.39", "moq": 100, "flags": []}],
        500)["quotes"][0]
    assert line["unit_price"] == expected["quoted_price_usd"]
    assert line["floor_price"] == expected["floor_price_usd"]
    assert Decimal(line["margin"]) >= Decimal("0.25")
    assert r1["below_floor"] is False
    # 模板草稿诚实分档：明示无模型、模板生成
    assert r1["draft"]["generation_mode"] == "template"
    assert "模板" in r1["draft"]["generation_note"]
    assert expected["quoted_price_usd"] in r1["draft"]["body"]

    # 2) 小单阶梯价破底线 → 抬至底线价并标红提示（不静默）
    r2 = er.register_request(space_id="sp-trade", raw_text=INQ2,
                             source="forward", now=now, path=store)
    line2 = r2["lines"][0]
    exp2 = quote.quote_offers(
        "hand cream", [{"supplier": "sim-supplier-b",
                        "product": "Hand Cream", "cost_usd": "0.068",
                        "moq": 500, "flags": []}], 500)["quotes"][0]
    assert line2["unit_price"] == exp2["quoted_price_usd"]
    assert line2["raised_to_floor"] is True
    assert r2["flags"] and any("底线" in f for f in r2["flags"])

    # 3) 客户目标价破 25% 底线 → 标红 + 审批拦截（绝不建审批单）
    r3 = er.register_request(space_id="sp-trade", raw_text=INQ3,
                             source="paste", now=now, path=store)
    assert r3["below_floor"] is True
    assert r3["lines"][0]["target_below_floor"] is True
    created = []
    with pytest.raises(er.ExternalRequestBlocked):
        er.request_send_approval(
            r3["id"], space_id="sp-trade",
            card_creator=lambda req: created.append(req) or "apr_x",
            path=store)
    assert created == []  # 破底线绝不建审批
    assert er.get_request(r3["id"], space_id="sp-trade",
                          path=store)["status"] != "pending_approval"

    # 4) 目录外产品 → 如实未匹配，不编产品不编价
    r4 = er.register_request(space_id="sp-trade", raw_text=INQ4,
                             source="paste", now=now, path=store)
    assert r4["status"] == "unmatched"
    assert r4["lines"] == []
    assert "toothbrush" not in r4["draft"]["body"].lower() or \
        "could you" in r4["draft"]["body"].lower()
    assert "$" not in r4["draft"]["body"]

    # 5) 多产品 + 跟进到期 + 审批流：未批准绝不发出，批准也只待发送
    r5 = er.register_request(space_id="sp-trade", raw_text=INQ5,
                             source="paste", now=now, path=store)
    assert {ln["sku"] for ln in r5["lines"]} == \
        {"CUSHION-01", "HANDCREAM-01"}
    assert r5["followup_due_at"] == now + 3 * 86400
    assert er.due_followups(now=now + 86400, path=store) == []
    due = er.due_followups(now=now + 3 * 86400 + 1, path=store)
    assert r5["id"] in {d["id"] for d in due}

    sent = []
    out = er.request_send_approval(
        r5["id"], space_id="sp-trade",
        card_creator=lambda req: "apr_test_1", path=store)
    assert out["status"] == "pending_approval"
    assert out["approval_id"] == "apr_test_1"
    # 未批准：状态停在 pending_approval，无任何发送痕迹
    assert out.get("sent_at") is None
    # 批准后也只标待发送（真发送等邮箱另批），绝不 sent
    synced = er.sync_approval_status(
        r5["id"], space_id="sp-trade",
        approval_lookup=lambda aid: "approved", path=store)
    assert synced["status"] == "ready_to_send"
    assert synced.get("sent_at") is None
    assert sent == []
    # 拒绝 → 回到草稿态
    r1b = er.request_send_approval(
        r1["id"], space_id="sp-trade",
        card_creator=lambda req: "apr_test_2", path=store)
    assert r1b["status"] == "pending_approval"
    synced = er.sync_approval_status(
        r1["id"], space_id="sp-trade",
        approval_lookup=lambda aid: "rejected", path=store)
    assert synced["status"] == "drafted"


def test_no_send_path_in_core():
    src = (ROOT / "src/ai/external_requests.py").read_text(
        encoding="utf-8")
    for banned in ("smtplib", "aiosmtplib", "imaplib", "sendmail",
                   "requests.post", "urllib.request.urlopen"):
        assert banned not in src, banned


def test_space_isolation_negative(er, store):
    r = er.register_request(space_id="sp-trade", raw_text=INQ1,
                            source="paste", path=store)
    # 跨 Space 读/改/审批一律按不存在
    assert er.get_request(r["id"], space_id="sp-other",
                          path=store) is None
    assert er.list_requests(space_id="sp-other", path=store) == []
    with pytest.raises(er.ExternalRequestError):
        er.request_send_approval(
            r["id"], space_id="sp-other",
            card_creator=lambda req: "apr_x", path=store)
    # 无 profile 的 Space 登记 fail-closed，不借用他 Space 目录
    with pytest.raises(er.ExternalRequestError):
        er.register_request(space_id="sp-other", raw_text=INQ1,
                            source="paste", path=store)
    # 状态计数只算本 Space
    st = er.status(space_id="sp-trade", path=store)
    assert st["total"] == 1
    st2 = er.status(space_id="sp-other", path=store)
    assert st2["total"] == 0


def test_unquotable_catalog_item_not_priced(er, store):
    r = er.register_request(
        space_id="sp-trade",
        raw_text="Please quote sunscreen 500 pcs. Fay <fay@example.com>",
        source="paste", path=store)
    assert r["lines"][0]["sku"] == "SUNSCREEN-01"
    assert r["lines"][0]["unit_price"] is None
    assert any("不可报价" in f or "证书" in f for f in r["flags"])
    assert "$" not in r["draft"]["body"]


def test_generic_default_pricing_without_trade_adapter(store):
    """通用面：无贸易适配器时用目录价 + 通用毛利底线，核心不依赖贸易。"""
    from src.ai import external_requests as er

    er.configure_profile(
        space_id="sp-generic", name="通用咨询",
        catalog=[{"sku": "SVC-1", "name": "Consulting Hour",
                  "keywords": ["consulting"], "unit_cost": "40",
                  "list_price": "100", "moq": 1, "unit": "hour"}],
        floor_margin="0.25", followup_days=5, path=store)
    r = er.register_request(
        space_id="sp-generic",
        raw_text="We need 10 consulting hours. G <g@example.com>",
        source="paste", path=store)
    assert r["status"] == "drafted"
    assert r["lines"][0]["unit_price"] == "100.00"
    assert Decimal(r["lines"][0]["margin"]) >= Decimal("0.25")


def test_followup_poll_notifies_once(er, store):
    now = 1_700_000_000.0
    r = er.register_request(space_id="sp-trade", raw_text=INQ1,
                            source="paste", now=now, path=store)
    notes = []
    out = er.poll_followups(
        now=now + 4 * 86400,
        notifier=lambda eid, title, body: notes.append((eid, title))
        or {"status": "sent"}, path=store)
    assert out["due"] == 1 and out["notified"] == 1
    assert notes and r["id"] in notes[0][0]
    # 同一到期周期不重复提醒
    out2 = er.poll_followups(
        now=now + 5 * 86400,
        notifier=lambda *a: notes.append(a) or {"status": "sent"},
        path=store)
    assert out2["notified"] == 0
    # 改期后重新到期可再提醒
    er.reschedule_followup(r["id"], space_id="sp-trade",
                           due_at=now + 6 * 86400, path=store)
    out3 = er.poll_followups(
        now=now + 6 * 86400 + 1,
        notifier=lambda *a: {"status": "sent"}, path=store)
    assert out3["notified"] == 1


def test_manual_price_edit_below_floor_blocked(er, store):
    r = er.register_request(space_id="sp-trade", raw_text=INQ1,
                            source="paste", path=store)
    edited = er.update_draft_price(
        r["id"], space_id="sp-trade", sku="CUSHION-01",
        unit_price="1.60", path=store)
    assert edited["below_floor"] is True
    with pytest.raises(er.ExternalRequestBlocked):
        er.request_send_approval(
            r["id"], space_id="sp-trade",
            card_creator=lambda req: "apr_x", path=store)


def test_patrol_hook_counts_followups():
    """巡检链挂点：external_poll 注入时报告带 external_requests 计数。"""
    import asyncio

    from src.ai.bot_patrol import run_patrol_once

    async def _run():
        return await run_patrol_once(
            pumps={}, queue=object(), estop_fn=lambda: False,
            notifier=lambda *a, **k: {"status": "sent"},
            anomaly_notifier=lambda *a, **k: {"status": "sent"},
            probation_lookup=lambda bot_id: "promoted",
            goals=[], radar_scan=lambda **k: {},
            rss_poll=lambda **k: {},
            external_poll=lambda **k: {"due": 2, "notified": 1,
                                       "errors": 0})

    report = asyncio.run(_run())
    assert report["external_requests"] == {
        "due": 2, "notified": 1, "errors": 0}
