"""生活组6项薄切片：旅行/购物比价(手动)/家庭预算/健康提醒/学习卡/关怀提醒。

口径：存量权威保留（reminders/finance_ledger/health_summary 不重造）；
购物拒绝自动爬电商、只手动录入标来源时间；健康本地优先 Bot 不可读；
提醒不外发；全部 Space 隔离 fail-closed，零新依赖。
"""
from __future__ import annotations

import pytest

from src.life import care, health_remind, household, shopping, study, trips
from src.life._common import LifeError


# ---- 旅行规划 ----
def test_trip_summary_conflicts_and_costs(tmp_path):
    p = tmp_path / "trips.json"
    t = trips.create_trip(space_id="s1", title="大阪", start="2027-03-01",
                          end="2027-03-04", destination="Osaka", path=p)
    trips.add_item(space_id="s1", trip_id=t["id"], kind="transport",
                   title="航班", start="2027-03-01T09:00", end="2027-03-01T13:00",
                   cost="1200", currency="CNY", booked_ref="MU123", path=p)
    trips.add_item(space_id="s1", trip_id=t["id"], kind="activity",
                   title="城堡", start="2027-03-01T12:00", end="2027-03-01T15:00",
                   cost="60", currency="CNY", path=p)
    trips.add_item(space_id="s1", trip_id=t["id"], kind="stay",
                   title="酒店", start="2027-03-05T15:00", end="2027-03-06T11:00",
                   cost="800", currency="CNY", path=p)
    s = trips.trip_summary(space_id="s1", trip_id=t["id"], path=p)
    assert s["days"] == 4
    assert s["cost_by_currency"] == {"CNY": "2060"}
    assert s["unbooked"] == 2
    assert len(s["conflicts"]) == 1
    assert len(s["outside_window"]) == 1
    assert s["booking_placed"] is False


def test_trip_cross_space_and_bad_dates(tmp_path):
    p = tmp_path / "trips.json"
    t = trips.create_trip(space_id="s1", title="x", start="2027-03-01",
                          end="2027-03-02", path=p)
    with pytest.raises(LifeError):
        trips.add_item(space_id="s2", trip_id=t["id"], kind="stay",
                       title="y", start="2027-03-01T10:00",
                       end="2027-03-01T12:00", path=p)
    with pytest.raises(LifeError):
        trips.trip_summary(space_id="s2", trip_id=t["id"], path=p)
    with pytest.raises(LifeError):
        trips.create_trip(space_id="s1", title="x", start="2027-03-03",
                          end="2027-03-01", path=p)
    with pytest.raises(LifeError):
        trips.create_trip(space_id="", title="x", start="2027-03-01",
                          end="2027-03-02", path=p)


# ---- 购物比价（手动录入） ----
def test_shopping_manual_compare_ranking_stale(tmp_path):
    p = tmp_path / "shop.json"
    shopping.add_offer(space_id="s1", item="耳机", merchant="A店", price="100",
                       shipping="10", qty=1, currency="CNY", source="人工看店页",
                       recorded_at="2026-12-20", path=p)
    shopping.add_offer(space_id="s1", item="耳机", merchant="B店", price="90",
                       shipping="30", qty=1, currency="CNY", source="人工询价",
                       recorded_at="2026-10-01", path=p)
    shopping.add_offer(space_id="s1", item="耳机", merchant="C店", price="15",
                       shipping="0", qty=1, currency="USD", source="人工",
                       recorded_at="2026-12-22", path=p)
    r = shopping.compare(space_id="s1", item="耳机", currency="CNY",
                         today="2026-12-23", path=p)
    assert [o["merchant"] for o in r["offers"]] == ["A店", "B店"]
    assert r["offers"][0]["landed_total"] == "110"
    assert r["offers"][1]["stale"] is True
    assert r["excluded_other_currency"] == 1
    assert r["order_placed"] is False and r["auto_scraped"] is False


def test_shopping_requires_source_and_space(tmp_path):
    p = tmp_path / "shop.json"
    with pytest.raises(LifeError):
        shopping.add_offer(space_id="s1", item="x", merchant="A", price="1",
                           currency="CNY", source="", recorded_at="2026-12-20",
                           path=p)
    with pytest.raises(LifeError):
        shopping.add_offer(space_id="s1", item="x", merchant="A", price="-1",
                           currency="CNY", source="人工",
                           recorded_at="2026-12-20", path=p)
    shopping.add_offer(space_id="s1", item="x", merchant="A", price="1",
                       currency="CNY", source="人工",
                       recorded_at="2026-12-20", path=p)
    assert shopping.compare(space_id="s2", item="x", currency="CNY",
                            today="2026-12-23", path=p)["offers"] == []


# ---- 家庭记账（预算层，账本归 finance_ledger） ----
def test_household_budget_over_finance_ledger(tmp_path):
    from src.ai import finance_ledger as fl
    fp, bp = tmp_path / "fin.json", tmp_path / "bud.json"
    fl.add_account(space_id="home", name="现金", account_type="asset", path=fp)
    fl.add_account(space_id="home", name="餐饮", account_type="expense", path=fp)
    fl.post_entry(space_id="home", entry_date="2026-12-05", memo="吃饭",
                  lines=[{"account": "餐饮", "amount": "300"},
                         {"account": "现金", "amount": "-300"}], path=fp)
    household.set_budget(space_id="home", account="餐饮", month="2026-12",
                         cap="250", finance_path=fp, path=bp)
    r = household.monthly_report(space_id="home", month="2026-12",
                                 finance_path=fp, path=bp)
    row = r["rows"][0]
    assert row["actual"] == "300" and row["cap"] == "250"
    assert row["over"] is True and row["remaining"] == "-50"
    # 跨 Space 科目不可设预算；非费用科目拒绝
    with pytest.raises(LifeError):
        household.set_budget(space_id="other", account="餐饮", month="2026-12",
                             cap="1", finance_path=fp, path=bp)
    with pytest.raises(LifeError):
        household.set_budget(space_id="home", account="现金", month="2026-12",
                             cap="1", finance_path=fp, path=bp)
    assert household.monthly_report(space_id="other", month="2026-12",
                                    finance_path=fp, path=bp)["rows"] == []


# ---- 健康提醒（本地，Bot 不可读，不诊断） ----
def test_health_reminder_due_ack_local_only(tmp_path):
    p = tmp_path / "health.json"
    s = health_remind.add_schedule(space_id="me", label="维生素",
                                   kind="medication", times=["08:00", "20:00"],
                                   path=p)
    due = health_remind.due_on(space_id="me", day="2026-12-23", path=p)
    assert [d["time"] for d in due["due"]] == ["08:00", "20:00"]
    assert due["bot_readable"] is False and due["sent_externally"] is False
    health_remind.ack(space_id="me", schedule_id=s["id"], day="2026-12-23",
                      time="08:00", path=p)
    due2 = health_remind.due_on(space_id="me", day="2026-12-23", path=p)
    assert [d["time"] for d in due2["due"]] == ["20:00"]
    assert health_remind.due_on(space_id="other", day="2026-12-23",
                                path=p)["due"] == []
    with pytest.raises(LifeError):
        health_remind.add_schedule(space_id="me", label="诊断",
                                   kind="diagnosis", times=["08:00"], path=p)
    with pytest.raises(LifeError):
        health_remind.ack(space_id="other", schedule_id=s["id"],
                          day="2026-12-23", time="20:00", path=p)


# ---- 学习辅导（间隔重复） ----
def test_study_spaced_repetition(tmp_path):
    p = tmp_path / "study.json"
    c = study.add_card(space_id="s1", deck="日语", front="猫", back="ねこ",
                       today="2026-12-23", path=p)
    assert [x["id"] for x in study.due_queue(
        space_id="s1", today="2026-12-23", path=p)] == [c["id"]]
    r1 = study.grade(space_id="s1", card_id=c["id"], quality=5,
                     today="2026-12-23", path=p)
    assert r1["interval_days"] == 1 and r1["due"] == "2026-12-24"
    r2 = study.grade(space_id="s1", card_id=c["id"], quality=5,
                     today="2026-12-24", path=p)
    assert r2["interval_days"] == 6
    r3 = study.grade(space_id="s1", card_id=c["id"], quality=1,
                     today="2026-12-30", path=p)
    assert r3["interval_days"] == 1 and r3["reps"] == 0
    assert study.due_queue(space_id="s2", today="2027-01-01", path=p) == []
    with pytest.raises(LifeError):
        study.grade(space_id="s2", card_id=c["id"], quality=5,
                    today="2026-12-23", path=p)
    with pytest.raises(LifeError):
        study.grade(space_id="s1", card_id=c["id"], quality=9,
                    today="2026-12-23", path=p)


# ---- 关怀提醒（不外发，限频） ----
def test_care_annual_and_stale_due(tmp_path):
    p = tmp_path / "care.json"
    a = care.add_person(space_id="s1", name="妈妈", relation="家人",
                        birthday="1960-01-02", last_contacted="2026-12-20",
                        path=p)
    b = care.add_person(space_id="s1", name="老友", relation="朋友",
                        last_contacted="2026-08-01", stale_days=90, path=p)
    due = care.due(space_id="s1", today="2026-12-30", lead_days=7, path=p)
    kinds = {(d["person_id"], d["kind"]) for d in due["due"]}
    assert (a["id"], "birthday") in kinds
    assert (b["id"], "stale_contact") in kinds
    assert due["sent_externally"] is False
    care.mark_reminded(space_id="s1", person_id=b["id"], today="2026-12-30",
                       path=p)
    due2 = care.due(space_id="s1", today="2026-12-31", lead_days=7, path=p)
    assert (b["id"], "stale_contact") not in {
        (d["person_id"], d["kind"]) for d in due2["due"]}
    assert care.due(space_id="s2", today="2026-12-30", path=p)["due"] == []
    with pytest.raises(LifeError):
        care.mark_contacted(space_id="s2", person_id=a["id"],
                            today="2026-12-30", path=p)


def test_care_feb29_birthday(tmp_path):
    p = tmp_path / "care.json"
    care.add_person(space_id="s1", name="闰日", birthday="2000-02-29", path=p)
    due = care.due(space_id="s1", today="2027-02-25", lead_days=7, path=p)
    assert due["due"] and due["due"][0]["date"] == "2027-02-28"
