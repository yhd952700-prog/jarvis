"""Fix batch K4 guards (connected 11,12,13, 2026-12-26).

11 language row opens options on click (whole settings row label
forwards to its control, not only the small trigger);
12 English chrome residue: role label singular Member, composite
permission/approval lines translate via pattern entries, user
content untouched (no entry rewrites employee names);
13 date-format description copy is about format, not timezone.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json").read_text(
    encoding="utf-8"))


def test_k4_settings_row_label_opens_control():
    # Line label area forwards the click to the row's control so
    # clicking 语言/界面语言 opens the language options.
    assert "set-tx" in SETTINGS
    assert "closest(\".set-ctl\")" in SETTINGS
    assert 'querySelector(".set-ctl button")' in SETTINGS


def test_k4_english_role_and_permission_chrome():
    assert EN["成员"] == "Member"
    assert EN["{{v1}}（已授 {{v2}}）"] == "{{v1}} (granted {{v2}})"
    assert EN["{{v1}}（已授 {{v2}}）（未单独配置）"] == (
        "{{v1}} (granted {{v2}}) (not separately configured)")
    appr = ("{{v1}}；对外发送/发布始终先批准；"
            "付款/购买/合同/支出/API Key 仍需 Hughes 确认")
    assert "outbound" in EN[appr]
    assert EN["权限模式 {{v1}}"] == "Permission mode: {{v1}}"
    assert EN["已撤销全部权限"] == "All permissions revoked"


def test_k4_date_format_copy_not_timezone():
    assert EN["通知、生日等日期按此显示"] == (
        "Notifications, birthdays, and other dates use this format")
