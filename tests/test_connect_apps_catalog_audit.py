"""114 应用目录审计守卫（2026-12-17）：前端接线标注须与后端真值一致，
分类动态生成，未接入如实标注；x OAuth 配置不完整须干净拒绝不漏 500。"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "connect_apps_catalog_audit",
    ROOT / "scripts/acceptance/connect_apps_catalog_audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def test_catalog_matches_backend_truth():
    apps, skills, tiers, stats, errors = audit.static_audit()
    assert errors == []
    # ci19: +8 providers (woocommerce/freshdesk/greenhouse/docusign/
    # canvas/fitbit/homeassistant/mercury), exact-locked
    assert stats["apps"] == 114 and stats["icons"] == 114
    assert stats["skills"] == 8 and stats["tools"] == 6
    assert stats["tiers"] == {"center": 8, "status": 10, "adapter": 15, "none": 81}
    assert sum(stats["categories"].values()) == 114
    assert len(stats["categories"]) == 20


def test_categories_dynamic_and_honest_labels():
    html = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert "const APP_CATS=[" not in html          # 分类不写死
    assert "function appCats()" in html            # 由 APPS 数据生成
    assert "appCatCounts" in html                  # 分类计数动态
    assert '"未接入"' in html and "状态读取失败" in html and "需要处理" in html
    assert '"drive":"google-drive"' in html        # 别名对齐后端 service_id


def test_x_oauth_incomplete_rejected_cleanly(tmp_path):
    from src.integrations.connection_center import ConnectionCenter
    center = ConnectionCenter(path=str(tmp_path / "cc.db"))
    with pytest.raises(ValueError, match="尚未接入"):
        center.begin_oauth("x", redirect_uri="http://127.0.0.1/cb")
    with pytest.raises(ValueError, match="不是 OAuth"):
        center.begin_oauth("notion", redirect_uri="http://127.0.0.1/cb")
