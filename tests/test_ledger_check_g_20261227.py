"""Ledger check G: shadow/invisible/consistency residual."""
import math
from src.common.ledger_value import (
    account_name_or_none, account_type_or_none, drill_text_or_none,
    expense_ocr_or_none, ledger_account_ids_or_none,
    ledger_batch_rows_or_none, ledger_date_or_none,
    ledger_detail_or_none, ledger_id_or_none, ledger_label_or_none,
    ledger_money_or_none, ledger_path_or_none,
    ledger_pricing_status_or_none, ledger_reason_text,
    ledger_version_or_none, name_for_export, space_id_or_none,
    stored_text_or_empty)

SPLIT = "sk-|" + "a" * 24


def test_shadow_identity_one_spelling():
    assert account_name_or_none("Ａssets:Cash") == "Assets:Cash"
    assert account_name_or_none("Assets:\u00a0Cash") == "Assets: Cash"
    assert account_name_or_none("Assets:  Cash") == "Assets: Cash"
    assert ledger_account_ids_or_none(["alice", "ａlice"]) == ["alice"]
    rows = ledger_batch_rows_or_none([("gpt", 1, 1), ("ｇpt", 2, 2)])
    assert [r[0] for r in rows] == ["gpt", "gpt"]
    assert drill_text_or_none("ａctor-1") == "actor-1"
    assert name_for_export("Ａssets") == "Assets"
    assert account_name_or_none("café") == "café"
    assert account_name_or_none("现金") == "现金"
    assert ledger_label_or_none("★") == "★"


def test_invisible_reserved_split_secret_refuse():
    for fn in (account_name_or_none, ledger_id_or_none,
               ledger_label_or_none, space_id_or_none):
        assert fn("\u0430ssets") is None
        assert fn("Cash\u2800") is None
        assert fn("Cash\u3164") is None
        assert fn("Cash\ufdd0") is None
        assert fn(":::") is None
        assert fn(SPLIT) is None
        assert fn("s.k.-" + "a" * 24) is None
    assert ledger_id_or_none("role:admin") is None
    assert space_id_or_none("global_legacy") is None
    assert space_id_or_none("__unassigned__") is None
    assert ledger_version_or_none("1.0\u2800") is None
    assert ledger_reason_text(SPLIT) is None
    assert expense_ocr_or_none(SPLIT) is None
    assert stored_text_or_empty(SPLIT) == ""
    assert ledger_path_or_none("/tmp/ＣＯＮ.txt") is None
    assert ledger_path_or_none("/tmp/backup-1") == "/tmp/backup-1"


def test_shadow_vocab_and_money():
    assert account_type_or_none("ａsset") == "asset"
    assert ledger_date_or_none("２０２６-１２-０１") == "2026-12-01"
    assert ledger_pricing_status_or_none("ｐriced") == "priced"
    assert ledger_money_or_none("１.５") == 1.5
    money = ledger_money_or_none(-0.0)
    assert money == 0.0 and math.copysign(1, money) == 1


def test_detail_shadow_keys_and_neg_zero():
    assert ledger_detail_or_none({"ａpi_key": "x"}) is None
    assert ledger_detail_or_none({"Cash": 1, "Ｃash": 2}) is None
    assert ledger_detail_or_none({"x": "a\u2800b"}) is None
    assert ledger_detail_or_none({"x": SPLIT}) is None
    out = ledger_detail_or_none({"x": -0.0, "ｎote": "ok"})
    assert out == {"x": 0.0, "note": "ok"}
    assert math.copysign(1, out["x"]) == 1
