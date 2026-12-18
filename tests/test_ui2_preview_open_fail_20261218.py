"""Hughes 2026-12-18 预览版点击弹「打开失败…检查后端」回归。

根因面:
1. adapter oauthReturn(?code/?error)越过 standalone 直接进 live,
   预览/静态托管同源无后端,点击请求不存在的后端。
2. 旧存档 advancedConfig 嵌套错型(disabled_skills 字符串等)让
   advSummaryHTML .join 抛 TypeError,pick/openCreate 弹打开失败。
3. standalone 单文件未内联 rig 资产仍 fetch rig.json(预览 404)。
4. 原型模式错误文案不应提后端。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = (ROOT / "ui2-workbench" / "adapter.js").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")


def test_standalone_oauth_return_never_live():
    assert "(oauthReturn && !standalone)" in ADAPTER
    # standalone 回跳形状参数被 scrub,不把 code 留在预览地址栏
    assert '["code", "error", "state"]' in ADAPTER
    # 显式 ?live=1 手动接真后端仍保留
    assert 'qs.get("live") === "1"' in ADAPTER


def test_advcfg_normalizes_nested_wrong_types():
    assert "disabled_skills:_strArr((c.skills_tools||{}).disabled_skills)" in INDEX
    assert "_col.peer_agent_ids=_strArr(_col.peer_agent_ids)" in INDEX
    assert "_sec.reserved_boundary=_strArr(_sec.reserved_boundary)" in INDEX
    assert "Number.isFinite(_bud.soft_limit_usd)" in INDEX


def test_pick_open_create_self_heal_retry():
    assert "function deepHealState()" in INDEX
    assert "if(!LIVE)deepHealState()" in INDEX
    assert "window.__ocHeal" in INDEX


def test_standalone_rig_no_fetch():
    assert "!window.__JARVIS_STANDALONE__" in INDEX.split("function rigEnabled")[1][:200]


def test_prototype_error_wording_no_backend():
    assert 'LIVE)?"请稍后重试；若一直失败，检查后端是否在运行":"本机旧数据' in INDEX
