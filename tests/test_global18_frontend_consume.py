"""全球扩展第十八批分片C契约测试：前端消费技能运行用量面。

逐项复核（基线 ddfd1b76，第十七批登记零调用 adapter 余 36）：
前批真接面无缺口维持；其余或已有同面呈现、或动作/明细面
不属既有入口，登记不造假面（见 REGISTRY 第十八批分片C增补）。

真缺口一处：技能库用量面 GET /v1/skills/library/usage
（require_human_principal 服务端裁定，usage_stats 按技能聚合
运行时审计日志）adapter skillLibraryUsage 已备前端零调用，
技能面只呈现已装/启用状态，启动/结束/成功/失败/审批请求
计数用户不可见。本批真接既有设置>通用>系统 ops 行
「技能运行」（不新增一级入口、不改工作台形态，用量只在
设置，桌面/手机同一 island）：

* 复用既有 adapter ``skillLibraryUsage`` 单通道，服务端
  require_human_principal 裁定不变，前端不伪造 Space 字段；
* 计数-only：有记录技能数/已启动/已结束/成功/失败/审批
  请求，不摊技能名单，不读 skill_id/skill_name/last_run_at/
  last_status/source 明细字段；
* 失败或未结束 warning、读取失败如实分档，行带 data-state；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_skill_usage_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "技能运行" in island
    assert "skillRunState" in island
    assert page.count('request("/v1/skills/library/usage"') == 1
    assert page.count("A.skillLibraryUsage()") == 1
    for label in ("有运行记录的技能 ", "已启动 ", "已结束 ",
                  "成功 ", "失败 ", "审批请求 ",
                  "只读计数不摊技能名单",
                  "技能管理走既有技能面",
                  "读不到技能运行用量", "读取失败",
                  "未结束 ", "运行正常", "暂无运行记录"):
        assert label in page, label
    view = page[page.index("function opsSkillRunView()"):]
    view = view[:view.index("function opsSnapshot()")]
    for leaked in ("skill_id", "skill_name", "last_run_at",
                   "last_status", "source"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_skill_usage_shape_consistent(tmp_path, monkeypatch):
    """后端 usage_stats 形状与前端消费字段对齐。"""
    from src.gateway import skill_library

    rows = [
        {"skill_id": "s1", "skill_name": "甲", "event": "start",
         "ts": "2026-12-19T09:00:00"},
        {"skill_id": "s1", "skill_name": "甲", "event": "finish",
         "status": "ok", "ts": "2026-12-19T09:01:00"},
        {"skill_id": "s2", "skill_name": "乙", "event": "start",
         "ts": "2026-12-19T10:00:00"},
        {"skill_id": "s2", "skill_name": "乙", "event": "finish",
         "status": "error", "ts": "2026-12-19T10:01:00"},
        {"skill_id": "s2", "skill_name": "乙",
         "event": "approval_requested", "ts": "2026-12-19T10:02:00"},
    ]
    (tmp_path / "audit-20261219.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows),
        encoding="utf-8")
    monkeypatch.setattr(skill_library, "audit_dir",
                        lambda: str(tmp_path))
    view = skill_library.usage_stats()
    assert view["total_runs_started"] == 2
    assert view["total_runs_finished"] == 2
    assert len(view["skills"]) == 2
    assert sum(s["runs_ok"] for s in view["skills"]) == 1
    assert sum(s["runs_failed"] for s in view["skills"]) == 1
    assert sum(s["approval_requests"] for s in view["skills"]) == 1
