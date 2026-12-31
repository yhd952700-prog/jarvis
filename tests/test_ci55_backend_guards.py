"""ci55-backend guards (CI 52690274909 backend cluster).

Root: mascot labelled judge fabricated an underscore-joined
prefix from space-separated prose tokens, so the vault approval
detail (field username; plaintext never echoed) and plain
prose (credit score explained in detail) were refused as
labelled secrets; vault approvals never created (forbidden
instead of awaiting_approval, 43 tests).
"""
from src.common.mascot_value import _labelled_bad_text
from src.common.permission_value import detail_or_none


def test_ci55_vault_detail_and_prose_keep():
    detail = (
        "条目类型 login（b7be06d2c6ea4aeb8f1a59773e7b7739）；"
        "用途：工具 system_status 执行时注入字段 username；"
        "批准后仅放行一次，明文不经浏览器回显。")
    assert detail_or_none(detail) == detail
    for prose in (
            "credit score explained in detail today",
            "bank account explained in detail",
            "magic link explained in the guide",
            "x username 一次明文不经浏览器回显。"):
        assert _labelled_bad_text(prose) is False, prose


def test_ci55_labelled_values_still_refuse():
    for bad in (
            "credit score 750",
            "magic_link abc123xyz456",
            "bank_account 6222021234567890",
            "pin code1234"):
        assert _labelled_bad_text(bad) is True, bad


def test_ci55_scheduler_numeric_value_payload_keeps():
    from src.common.scheduler_value import judged_enqueue_payload

    assert judged_enqueue_payload({"value": 7}) == {"value": 7}
    assert judged_enqueue_payload({"value": 11}) == {"value": 11}
    assert judged_enqueue_payload(
        {"password": "hunter2value", "value": 7}) == {"value": 7}


def test_ci55_diagnostic_message_and_gate_id_keep():
    from src.common.approval_value import text_or_empty
    from src.common.diagnostics_value import judged_text

    msg = ("诊断包内每个成员都含明文凭据"
           "（README.txt、summary.json），没有可安全转发的文件。")
    assert judged_text(msg, 512) == msg
    assert text_or_empty("apr_000000000001", 128) == "apr_000000000001"
    # Labelled phone/PII still refuses on approval text.
    assert text_or_empty("my pin is 1234", 128) == ""


def test_ci55_registry_ack_prose_keeps_secret_refuses():
    from src.common.license_value import exact_text, MAX_EXPRESSION

    ack = ("Elastic License 2.0 属 source-available，非 OSI 开源："
           "禁止将 Phoenix 作为托管服务提供给第三方，禁止规避其付费功能。"
           "本项目不再分发 Phoenix，代码侧亦无任何 import；若未来要恢复"
           "可观测后端，须先解决许可证问题，不得直接改回现役依赖。")
    assert exact_text(ack, limit=MAX_EXPRESSION) == ack
    assert exact_text("sk-" + "a" * 40, limit=MAX_EXPRESSION) is None
