"""外部请求处理 fail-open 探查回归（2026-12-24 closeout）。

通用面（无贸易适配器依赖）：破底线绕过（目录负价/负成本、目标价
币种与格式、数量边界）、审批后改价、底线变更后旧草稿、账本损坏
吞空、适配器路径逃逸、草稿模板注入、跟进 NaN、审批终态卡死。
"""
from __future__ import annotations


import pytest

from src.ai import external_requests as er

CAT = [{"sku": "A", "name": "Widget", "keywords": ["widget"],
        "unit_cost": "40", "list_price": "100", "moq": 10,
        "unit": "pc"}]


@pytest.fixture()
def store(tmp_path):
    path = tmp_path / "ext.json"
    er.configure_profile(space_id="sp", name="t", catalog=CAT,
                         floor_margin="0.25", path=path)
    return path


def _reg(store, text="widget 100 pcs, a@b.com"):
    return er.register_request(space_id="sp", raw_text=text, path=store)


def _approve(store, rid):
    return er.request_send_approval(
        rid, space_id="sp", card_creator=lambda r: "apr1", path=store)


# --- 目录/价格数值边界 -------------------------------------------------

@pytest.mark.parametrize("cat", [
    [{"sku": "A", "name": "W", "keywords": ["widget"],
      "unit_cost": "40", "list_price": "-5"}],
    [{"sku": "A", "name": "W", "keywords": ["widget"],
      "unit_cost": "40", "list_price": "0"}],
    [{"sku": "A", "name": "W", "keywords": ["widget"],
      "unit_cost": "-40", "list_price": "10"}],
    [{"sku": "A", "name": "W", "keywords": ["widget"],
      "unit_cost": "NaN", "list_price": "10"}],
    [{"sku": "A", "name": "W", "keywords": ["widget"],
      "unit_cost": "40", "list_price": "Infinity"}],
    [{"sku": "A", "name": "W", "keywords": "widget",
      "unit_cost": "40", "list_price": "100"}],
    [{"sku": "A", "name": "W", "keywords": ["widget"], "moq": "abc"}],
    [{"sku": "A", "name": "W", "keywords": ["widget"]},
     {"sku": "A", "name": "W2", "keywords": ["widget2"]}],
])
def test_bad_catalog_rejected_at_configure(tmp_path, cat):
    with pytest.raises(er.ExternalRequestError):
        er.configure_profile(space_id="sp", name="t", catalog=cat,
                             path=tmp_path / "s.json")


@pytest.mark.parametrize(
    "price", ["NaN", "Infinity", "-1", "0", "abc", "1e999"])
def test_bad_price_edit_rejected(store, price):
    r = _reg(store)
    with pytest.raises(er.ExternalRequestError):
        er.update_draft_price(r["id"], space_id="sp", sku="A",
                              unit_price=price, path=store)


# --- 目标价币种/格式 ---------------------------------------------------
# cost 40、底线 25% -> 底线价 53.33；目标 45 破底线。

@pytest.mark.parametrize("text", [
    "widget 100 pcs target USD 45",
    "widget 100 pcs target 45 USD",
    "widget 100 pcs target $45",
    "widget 100 pcs budget $10000, target price USD 45",
    "widget 100 pcs, shipping $5, target price USD 45",
])
def test_target_price_below_floor_detected(store, text):
    r = _reg(store, text)
    assert r["lines"][0]["target_price"] == "45"
    assert r["below_floor"] is True
    with pytest.raises(er.ExternalRequestBlocked):
        _approve(store, r["id"])


def test_target_price_non_usd_currency_blocks(store):
    r = _reg(store, "widget 100 pcs target EUR 45")
    assert r["below_floor"] is True
    assert any("EUR" in f for f in r["flags"])
    with pytest.raises(er.ExternalRequestBlocked):
        _approve(store, r["id"])


def test_target_price_thousands_separator(store):
    r = _reg(store, "widget 100 pcs target USD 4,500")
    assert r["lines"][0]["target_price"] == "4500"
    assert r["below_floor"] is False


# --- 数量边界 ----------------------------------------------------------

def test_qty_zero_and_decimal_not_misparsed(store):
    r = _reg(store, "widget 0 pcs")
    assert r["lines"][0]["qty"] >= 10  # 按 MOQ 估算并标 assumed
    assert r["lines"][0]["qty_assumed"] is True
    r2 = _reg(store, "widget 2.5 pcs")
    assert r2["lines"][0]["qty"] != 5


def test_below_moq_blocks_approval(store):
    r = _reg(store, "widget 9 pcs")
    assert r["lines"][0]["moq_ok"] is False
    with pytest.raises(er.ExternalRequestBlocked):
        _approve(store, r["id"])


# --- 审批状态完整性 ----------------------------------------------------

def test_price_edit_after_approval_request_blocked(store):
    r = _reg(store)
    _approve(store, r["id"])
    with pytest.raises(er.ExternalRequestBlocked):
        er.update_draft_price(r["id"], space_id="sp", sku="A",
                              unit_price="41", path=store)
    er.sync_approval_status(r["id"], space_id="sp",
                            approval_lookup=lambda a: "approved",
                            path=store)
    with pytest.raises(er.ExternalRequestBlocked):
        er.update_draft_price(r["id"], space_id="sp", sku="A",
                              unit_price="41", path=store)
    got = er.get_request(r["id"], space_id="sp", path=store)
    assert got["status"] == "ready_to_send"
    assert got["lines"][0]["unit_price"] == "100.00"


def test_floor_raise_after_draft_blocks_approval(store):
    r = _reg(store)  # margin 0.60
    er.configure_profile(space_id="sp", name="t", catalog=CAT,
                         floor_margin="0.9", path=store)
    with pytest.raises(er.ExternalRequestBlocked):
        _approve(store, r["id"])


def test_sync_approved_but_now_below_floor_not_ready(store):
    r = _reg(store)
    _approve(store, r["id"])
    er.configure_profile(space_id="sp", name="t", catalog=CAT,
                         floor_margin="0.9", path=store)
    syn = er.sync_approval_status(
        r["id"], space_id="sp",
        approval_lookup=lambda a: "approved", path=store)
    assert syn["status"] != "ready_to_send"
    assert syn["below_floor"] is True


@pytest.mark.parametrize("decision", ["superseded", "invalidated"])
def test_sync_terminal_decisions_unstick(store, decision):
    r = _reg(store)
    _approve(store, r["id"])
    syn = er.sync_approval_status(
        r["id"], space_id="sp",
        approval_lookup=lambda a: decision, path=store)
    assert syn["status"] == "drafted"
    assert syn["approval_id"] is None
    _approve(store, r["id"])  # 可重新申请，不卡死


# --- 账本损坏 fail-closed ----------------------------------------------

def test_corrupt_ledger_not_swallowed_or_overwritten(store):
    _reg(store)
    store.write_text("{corrupt!!", encoding="utf-8")
    with pytest.raises(er.ExternalRequestError):
        er.list_requests(space_id="sp", path=store)
    with pytest.raises(er.ExternalRequestError):
        er.configure_profile(space_id="sp2", name="x", catalog=[],
                             path=store)
    assert store.read_text(encoding="utf-8") == "{corrupt!!"


@pytest.mark.parametrize("raw", [
    '{"profiles": [], "requests": {}}',
    '{"profiles": {}, "requests": [{"id": "x"}]}',
    '[]',
])
def test_wrong_shape_ledger_rejected(store, raw):
    store.write_text(raw, encoding="utf-8")
    with pytest.raises(er.ExternalRequestError):
        er.poll_followups(now=9e18, notifier=lambda *a: 1, path=store)


def test_missing_ledger_is_empty(tmp_path):
    assert er.list_requests(
        space_id="sp", path=tmp_path / "none.json") == []


# --- 适配器路径逃逸 ----------------------------------------------------

@pytest.mark.parametrize("adapter", [
    "src/ai/external_requests.py",
    "tests/test_external_requests.py",
    "scripts/verify_u51_external_anchor.py",
    "../outside.py",
    "/etc/passwd",
])
def test_adapter_outside_skills_rejected(tmp_path, adapter):
    with pytest.raises(er.ExternalRequestError):
        er.configure_profile(space_id="sp", name="t", catalog=CAT,
                             pricing_adapter=adapter,
                             path=tmp_path / "s.json")


# --- 草稿模板注入 --------------------------------------------------------

@pytest.mark.parametrize("template", [
    "{greeting} {unknown}",
    "{name.__class__} {lines}",
    "{lines[0]}",
    "{greeting!r} {lines}",
])
def test_bad_draft_template_rejected(tmp_path, template):
    with pytest.raises(er.ExternalRequestError):
        er.configure_profile(space_id="sp", name="t", catalog=CAT,
                             draft_template=template,
                             path=tmp_path / "s.json")


def test_good_draft_template_still_works(tmp_path):
    path = tmp_path / "s.json"
    er.configure_profile(space_id="sp", name="t", catalog=CAT,
                         draft_template="{greeting}\n{lines}\n{name}",
                         path=path)
    r = er.register_request(space_id="sp",
                            raw_text="widget 100 pcs, a@b.com",
                            path=path)
    assert "USD 100.00" in r["draft"]["body"]


# --- 跟进提醒 ------------------------------------------------------------

@pytest.mark.parametrize("due", [float("nan"), float("inf")])
def test_reschedule_non_finite_rejected(store, due):
    r = _reg(store)
    with pytest.raises(er.ExternalRequestError):
        er.reschedule_followup(r["id"], space_id="sp", due_at=due,
                               path=store)


def test_core_zero_outbound_still():
    from pathlib import Path
    src = Path(er.__file__).read_text(encoding="utf-8")
    for banned in ("smtplib", "imaplib", "sendmail", "urlopen",
                   "requests.post", "socket"):
        assert banned not in src, banned
    api = (Path(er.__file__).parent.parent / "gateway"
           / "external_requests_api.py").read_text(encoding="utf-8")
    for banned in ("smtplib", "imaplib", "sendmail", "urlopen"):
        assert banned not in api, banned


# --- ready_to_send 过期 fail-closed（能力缺口审计 20261226）-----------

def _ready(store):
    r = _reg(store)
    _approve(store, r["id"])
    syn = er.sync_approval_status(
        r["id"], space_id="sp",
        approval_lookup=lambda aid: "approved", path=store)
    assert syn["status"] == "ready_to_send"
    assert syn["ready_at"] > 0
    return syn


def test_fresh_ready_not_expired(store):
    syn = _ready(store)
    out = er.poll_followups(now=syn["ready_at"] + 3600,
                            notifier=lambda *a: 1, path=store)
    assert out["expired_ready"] == 0
    got = er.get_request(syn["id"], space_id="sp", path=store)
    assert got["status"] == "ready_to_send"


def test_stale_ready_expires_back_to_draft(store):
    syn = _ready(store)
    out = er.poll_followups(
        now=syn["ready_at"] + er.READY_TO_SEND_TTL_SECONDS + 1,
        notifier=lambda *a: 1, path=store)
    assert out["expired_ready"] == 1
    got = er.get_request(syn["id"], space_id="sp", path=store)
    assert got["status"] == "drafted"
    assert got["approval_id"] is None
    assert got["ready_at"] is None
    assert any("过期" in f for f in got["flags"])
    # 过期后可重新申请审批，不卡死
    again = _approve(store, syn["id"])
    assert again["status"] == "pending_approval"


def test_legacy_ready_without_ready_at_uses_updated_at(store):
    import json
    syn = _ready(store)
    raw = json.loads(store.read_text())
    for req in raw["requests"]:
        req.pop("ready_at", None)
        req["updated_at"] = syn["ready_at"] - \
            er.READY_TO_SEND_TTL_SECONDS - 10
    store.write_text(json.dumps(raw))
    out = er.poll_followups(now=syn["ready_at"],
                            notifier=lambda *a: 1, path=store)
    assert out["expired_ready"] == 1


def test_ready_with_invalid_time_expires_fail_closed(store):
    import json
    syn = _ready(store)
    raw = json.loads(store.read_text())
    for req in raw["requests"]:
        req["ready_at"] = "not-a-time"
    store.write_text(json.dumps(raw))
    out = er.poll_followups(now=syn["ready_at"],
                            notifier=lambda *a: 1, path=store)
    assert out["expired_ready"] == 1
    got = er.get_request(syn["id"], space_id="sp", path=store)
    assert got["status"] == "drafted"
