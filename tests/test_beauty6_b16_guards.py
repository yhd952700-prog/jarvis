"""Beauty6 b16: create-Bot advanced settings vs backend, item by item.

Backend authority: src/workbench/advanced_config.py six groups +
creation_draft ADVANCED_KEYS whitelist. Every backend-supported
create-time field must be settable in the create form (or named in
the form with where it is set after creation) -- nothing silently
invisible (Hughes 2026-12-26 18:58).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREATE = (ROOT / "frontend/src/workbench/create-island.tsx").read_text(
    encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
BACKEND = (ROOT / "src/workbench/advanced_config.py").read_text(
    encoding="utf-8")


def test_b16_permission_profile_and_approval_full():
    # Backend vocabularies, create form must offer them (template has
    # no runtime distinction or label anywhere; not a fake option).
    for code in ("inherit_global", "readonly", "custom", "all_open"):
        assert code in BACKEND and code in CREATE, code
    for code in ("ask_all", "ask_risky", "auto_all"):
        assert code in BACKEND and code in CREATE, code
    assert "权限档位" in CREATE
    # Bridge must forward it through the draft chain.
    assert "permission_profile:adv.permProfile" in HOST


def test_b16_backup_model_and_split_plugins_mcp():
    assert "backupModel" in CREATE and "备用模型" in CREATE
    assert "backupModel:adv.backupModel" in HOST
    # plugins / mcp are separate backend booleans, separate controls.
    assert "fPlugins" in CREATE and "fMcp" in CREATE
    assert "plugins_enabled:adv.plugins" in HOST
    assert "mcp_enabled:adv.mcp" in HOST
    assert "pluginsMcp" not in CREATE


def test_b16_post_create_fields_named_in_form():
    # Backend fields set after creation must say where, in the form.
    for text in ("工具类别", "通知", "美元软上限", "协作名单",
                 "汇报对象"):
        assert text in CREATE, text
