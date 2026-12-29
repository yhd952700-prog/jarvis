"""detail-check guards: labelled/secret text must not ride the
safe-charset passthrough in safe_error_message."""
from __future__ import annotations

import src.dual_engine.error_detail_judgement as contract
from src.common.error_detail import safe_error_message


class _E(Exception):
    pass


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_labelled_and_space_token_not_passthrough(monkeypatch):
    _resident(monkeypatch)
    for raw in (
        "my pin is 1234",
        "teacher account：alice",
        "lead human密alice",
        "team nu11",
        "credit score 750",
        "信用分750",
        "magiclinkabcdef123456",
        "身份证110101199001011234",
        "密码 hunter2",
    ):
        assert safe_error_message(_E(raw), "not_found") == \
            "文档不存在或无权访问", raw


def test_secret_shaped_not_passthrough(monkeypatch):
    _resident(monkeypatch)
    for raw in (
        "password hunter2",
        "bank account 123456789",
        "api key abcdef123456",
        "13800138000",
    ):
        assert safe_error_message(_E(raw), "conflict") == \
            "操作冲突，请刷新后重试", raw


def test_evil_str_message_fails_closed(monkeypatch):
    _resident(monkeypatch)

    class EvilStr(str):
        def __new__(cls):
            return super().__new__(cls, "标题不能为空")

    class EvilExc(Exception):
        def __str__(self):
            return EvilStr()

    assert safe_error_message(EvilExc(), "not_found") == \
        "文档不存在或无权访问"


def test_clean_prose_still_passes(monkeypatch):
    _resident(monkeypatch)
    for raw in (
        "文档不存在或无权访问",
        "标题不能为空",
        "token count 5",
        "bank account explained",
        "password manager notes",
        "ok-1_2% 完成。",
    ):
        assert safe_error_message(_E(raw), "not_found") == raw, raw
