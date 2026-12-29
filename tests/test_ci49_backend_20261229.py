"""ci49-backend:判定过reach回归（CI 52578348043）。

根因：labelled/namespace secret 判定被套到权限词表、文档正文、
路径组件、字段名、路由键、端点 URL 等非凭据面，合法内部值被拒
（account:read 权限、SKILL.md frontmatter、pytest tmp 目录、
成员的Bot、诊断 README、loopback token 端点、yaml 字段名、
tray 路由指纹）。修法：这些面只拒真实凭据值，identity/label
面判定不变。
"""
from src.common.calendar_value import event_id_or_none
from src.common.failure_value import failure_params_or_none
from src.common.identity_value import permission_or_none, permissions_or_none
from src.common.leak_scan import scan_text
from src.common.oauth_value import endpoint_text_or_none, scopes_judged
from src.common.path_value import alias_component_or_none, component_or_none
from src.common.profile_value import profile_or_none
from src.common.scope_value import route_key_or_none
from src.common.skill_value import skill_body_or_none
from src.common.yaml_value import parse_yaml_mapping

SECRET = "s" + "k-" + "a" * 32


def test_permission_vocabulary_not_credential():
    assert permission_or_none("account:read") == "account:read"
    assert permissions_or_none({"account:read", "model:use"})
    assert permission_or_none(SECRET) is None


def test_params_document_not_dropped():
    doc = "---\nname: learned-a1231812d5c9\ndescription: x\n---\nbody\n"
    assert failure_params_or_none({"text": doc}) == {"text": doc}
    assert failure_params_or_none({"text": SECRET}) == {}


def test_path_component_label_words_keep():
    name = "test_approval_card_and_decisio0"
    assert component_or_none(name) == name
    assert alias_component_or_none(name) == name
    assert component_or_none(SECRET) is None


def test_skill_body_and_bot_name():
    assert skill_body_or_none("# 技能\nname: learned-a123\n") is not None
    assert skill_body_or_none(SECRET) is None
    assert profile_or_none("name", "成员的Bot") == "成员的Bot"


def test_diagnostic_readme_prose_not_leak():
    assert scan_text("这个包不含你的密钥、令牌或密码\n") == {}
    assert scan_text("密码：abc123456\n")


def test_endpoint_scope_yaml_route_faces():
    assert endpoint_text_or_none("http://127.0.0.1:9000/token")
    assert scopes_judged(["read", "account:read"]) == ["read", "account:read"]
    assert parse_yaml_mapping("api_key:\n  enabled: true\n")
    route = "http://127.0.0.1:8080/v1/policy/approvals/pending#abc123def456"
    assert route_key_or_none(route) == route
    assert event_id_or_none("abc@google.com") == "abc@google.com"


def test_batch3_faces():
    from src.common.auth_value import api_key_id_or_none
    from src.common.backup_value import judged_optional_path_text
    from src.common.catalog_value import label_or_none
    from src.common.compliance_value import compliance_exact_text_or_none
    from src.common.grant_value import grant_reason_or_none
    from src.common.owner_value import approvers_or_none
    from src.common.privacy_value import judged_key_id
    from src.common.report_value import judged_report_params
    from src.common.secret_value import secret_path
    from src.common.space_value import rel_path_or_none, space_name_or_none
    from src.common.verdict_value import judged_verdict_space

    assert judged_key_id("key-2026-01") == "key-2026-01"
    assert api_key_id_or_none("key-2026-01") == "key-2026-01"
    prose = ("Maintain a policy that addresses information "
             "security for all personnel")
    assert compliance_exact_text_or_none(prose) == prose
    assert compliance_exact_text_or_none("magic_link-abc123xyz") is None
    assert space_name_or_none("null corp") == "null corp"
    assert rel_path_or_none("credit-score-explained.txt")
    assert rel_path_or_none("credit-score-750.txt") is None
    assert judged_verdict_space("GLOBAL_LEGACY") == "global_legacy"
    assert grant_reason_or_none("api_key_id: abc123")
    assert approvers_or_none(["alice", "account:alice"]) == {"alice"}
    assert label_or_none("(null)", allow_reserved=True) == "(null)"
    assert label_or_none("(null)") is None
    assert secret_path("/tmp/test_card_short_number_masked0/secrets")
    assert judged_optional_path_text(
        "/tmp/test_wrong_password_leaves0/backups")
    params = judged_report_params(
        {"repo_token": 3, "cells": [
            {"kind": "int", "value": "2", "special": None}]})
    assert params["repo_token"] == 3
    assert params["cells"][0]["value"] == "2"
