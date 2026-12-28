"""Ledger check E: ledger_value exact/secret/unbounded residual."""
from src.common.ledger_value import (
    account_name_or_none, account_type_or_none, drill_field_or_none,
    drill_text_or_none, expense_amount_or_none, expense_merchant_or_none,
    expense_ocr_or_none, ledger_account_ids_or_none,
    ledger_batch_rows_or_none, ledger_count_or_none,
    ledger_date_or_none, ledger_detail_or_none, ledger_index_or_none,
    ledger_label_or_none, ledger_money_or_none, ledger_path_or_none,
    ledger_period_or_none, ledger_pricing_status_or_none,
    ledger_reason_text, name_for_export, space_id_or_none,
    stored_detail_or_empty, stored_text_or_empty, stored_text_or_none)

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *a):
        return "admin"

    def lower(self, *a):
        return "asset"


class EvilInt(int):
    def __le__(self, o):
        return True

    def __lt__(self, o):
        return False


class EvilEq:
    def __eq__(self, o):
        return True

    __hash__ = object.__hash__


def test_exact_and_secret_text_faces():
    assert account_name_or_none(EvilStr("garbage")) is None
    assert account_type_or_none(EvilStr("garbage")) is None
    assert ledger_date_or_none(EvilStr("2026-01-01")) is None
    for fn in (account_name_or_none, space_id_or_none,
               ledger_label_or_none, expense_merchant_or_none):
        assert fn(SECRET) is None
        assert fn("cash\u2060x") is None
        assert fn("cash\ud800") is None
    assert ledger_path_or_none("/tmp/" + SECRET) is None
    assert account_name_or_none("  Assets:Cash  ") == "Assets:Cash"
    assert account_name_or_none("现金") == "现金"
    assert account_type_or_none(" Asset ") == "asset"
    assert ledger_date_or_none("2026-12-01") == "2026-12-01"
    assert ledger_path_or_none("/tmp/backup-1") == "/tmp/backup-1"


def test_exact_numbers_and_money():
    assert expense_amount_or_none(EvilInt(10 ** 30)) is None
    assert expense_amount_or_none(250) == 250
    assert ledger_period_or_none(EvilInt(99999), 1) is None
    assert ledger_period_or_none(2026, 12) == (2026, 12)
    assert ledger_index_or_none(EvilInt(1), 3) is None
    assert ledger_count_or_none(EvilInt(10 ** 9)) is None
    assert ledger_money_or_none(10 ** 400) is None
    evil_float = type("E", (float,),
                      {"__float__": lambda s: 999.0})(1.0)
    assert ledger_money_or_none(evil_float) is None
    assert ledger_money_or_none("0.5") == 0.5
    assert ledger_money_or_none(2) == 2.0
    assert ledger_pricing_status_or_none(EvilEq()) is None
    assert ledger_pricing_status_or_none("priced") == "priced"


def test_account_ids_judged():
    assert ledger_account_ids_or_none("alice") == ["alice"]
    assert ledger_account_ids_or_none(SECRET) == []
    assert ledger_account_ids_or_none("x" * 5000) == []
    evil = type("E", (list,),
                {"__iter__": lambda s: iter(["admin"])})()
    assert ledger_account_ids_or_none(evil) == []
    assert ledger_account_ids_or_none(
        [SECRET, "x" * 5000, "a\nb", "alice", "alice", ""]) == \
        ["alice", ""]
    assert ledger_account_ids_or_none(None) is None


def test_detail_reason_stored_bounded_plain():
    detail = {"count": 2, "rows": [{"path": "a.py"}]}
    clean = ledger_detail_or_none(detail)
    assert clean == detail and clean is not detail
    assert clean["rows"] is not detail["rows"]
    assert ledger_detail_or_none({SECRET: 1}) is None
    assert ledger_detail_or_none({"note": SECRET}) is None
    assert ledger_detail_or_none({"api_key": "plain"}) is None
    assert ledger_detail_or_none(
        {str(i): "x" * 1000 for i in range(2000)}) is None
    assert ledger_detail_or_none({"n": 10 ** 400}) is None
    assert stored_detail_or_empty({"note": SECRET}) == {}
    assert stored_detail_or_empty(detail) == detail
    assert ledger_reason_text("failed " + SECRET) is None
    assert ledger_reason_text(EvilStr("x")) is None
    assert ledger_reason_text("plain failure") == "plain failure"
    assert expense_ocr_or_none("receipt " + SECRET) is None
    assert expense_ocr_or_none("receipt total 10") is not None
    assert stored_text_or_empty(SECRET) == ""
    assert stored_text_or_empty("x" * 6000000) == ""
    assert stored_text_or_empty("note") == "note"
    assert stored_text_or_none(SECRET) is None
    assert name_for_export(SECRET) == ""
    assert "\u202e" not in name_for_export("Cash\u202eevil")
    assert len(name_for_export("x" * 100000)) <= 1024
    assert name_for_export("Cash USD") == "Cash USD"


def test_batch_and_drill_faces():
    assert ledger_batch_rows_or_none([(SECRET, 1, 2)]) is None
    evil_row = type("E", (list,), {
        "__getitem__": lambda s, i: ["m", 1, 2][i],
        "__len__": lambda s: 3})()
    assert ledger_batch_rows_or_none([evil_row]) is None
    rows = ledger_batch_rows_or_none(iter([("m", 1, 2)]))
    assert rows == [("m", 1, 2, 0, 0)]
    assert ledger_batch_rows_or_none(
        (("m", 1, 2) for _ in range(100001))) is None
    assert drill_text_or_none(SECRET) is None
    assert drill_text_or_none("actor-1") == "actor-1"
    assert drill_field_or_none("actor", SECRET) is None
    assert drill_field_or_none("actor", "actor-1") == "actor-1"
