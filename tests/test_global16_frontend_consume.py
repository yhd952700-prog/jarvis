"""全球扩展第十六批分片C契约测试：前端消费企业知识库面。

逐项复核（基线 64dcf538，第十五批登记零调用余 32；本机更宽
口径 request 函数 347 定义逐个计数 A./JarvisAdapter. 调用，
零调用 38，差 6 为 usageByTask/searchAllFiles/
checkMemberEmail/desktopSessionControl/listEnterpriseDocuments/
opsLedgerDrilldown，前批登记未列、本批一并登记评估）：
DBOS/Activepieces/OTel/structlog/ready 子系统/排程队列/
出网登记/身份账本/插件登记/待确认提醒/操作台舰队路由/
日报排行/待办余额告警均已真接（前批）；tenacity/
cachetools/portalocker/simpleeval/jsonschema/
email-validator/packaging/PyYAML/charset-normalizer/
Pillow/pywebpush/idna/python-dateutil/platformdirs/
jsonpointer/markdown-it-py 为后端基础设施无 UI 面
（登记复核，不造假面）。

真缺口一处：企业知识库面 GET /v1/knowledge/enterprise/status
（require_viewer 服务端裁定，status_counts 文档/分块/分类/
已过期/临期计数）adapter knowledgeEnterpriseStatus 已备
前端零调用，p35 知识中心卡文案称「企业知识已接后端接口」
而 p35bLoad knowledge 只读 knowledgeStatus+
listKnowledgeDocuments，过期/临期计数用户不可见。本批
真接既有设置>通用>系统 ops 行「企业知识库」（不新增
一级入口、不改工作台形态，桌面/手机同一 island）：

* 复用既有 adapter ``knowledgeEnterpriseStatus`` 单通道，
  服务端 require_viewer（账号/Space 作用域）裁定不变，
  前端不伪造 Space 字段；
* 计数-only：文档/分块/分类/已过期/30 天内临期，
  不摊文档名单，不显示后端返回的存储路径；
* 已过期/临期 warning、读取失败如实分档，行带
  data-state 机读状态；
* expiringEnterpriseDocuments 明细面维持登记（status
  已含 expired/expiring 计数，不开第二通道）；
* 双入口 ui2-clean/ui2-workbench md5 一致。
enterprise 指本仓企业知识库功能，非 OpenMausBot
enterprise/ee。
"""
from __future__ import annotations

import hashlib
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_enterprise_kb_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "企业知识库" in island
    assert "kbState" in island
    # 既有 adapter 单通道：定义一处、宿主调用一处
    # fe17/buttons: 宿主带当前空间提示，后端验成员（非成员 404）
    assert page.count('"/v1/knowledge/enterprise/status"') == 1
    assert page.count("A.knowledgeEnterpriseStatus(curSpaceId())") == 1
    # fe18/buttons: 临期明细经同一 adapter 单通道真接（带当前
    # 空间、后端验成员），宿主调用恰一处，不开第二通道
    assert page.count("A.expiringEnterpriseDocuments(30,20,curSpaceId())") == 1
    for label in ("文档 ", "分块 ", "分类 ", "已过期 ",
                  "30 天内临期", "无过期临期",
                  "计数行不摊文档名单",
                  "文档处理走既有知识中心面",
                  "读不到企业知识库状态", "读取失败"):
        assert label in page, label
    # 计数-only：view 不读存储路径字段
    view = page[page.index("function opsKbView()"):]
    view = view[:view.index("function opsMemoryGraphView()", 10)]  # ci-i next view
    for leaked in ("knowledge_store", "memory_store", "store",
                   "documents.map", "title"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_enterprise_kb_status_shape_consistent(tmp_path, monkeypatch):
    """后端 status_counts 形状与前端消费字段对齐。"""
    monkeypatch.setenv(
        "JARVIS_KNOWLEDGE_ENTERPRISE_DB", str(tmp_path / "kb.sqlite3"))
    monkeypatch.setenv(
        "JARVIS_KNOWLEDGE_MEMORY_DB", str(tmp_path / "memory.sqlite3"))
    monkeypatch.setenv(
        "JARVIS_KNOWLEDGE_FILES_DIR", str(tmp_path / "files"))
    from src.ai.knowledge import service
    from src.ai.knowledge.service import Viewer

    alice = Viewer("alice", ("alice",), False)
    soon = (date.today() + timedelta(days=5)).isoformat()
    service.ingest_text(
        alice, text="企业知识库常青文档正文。", title="常青",
        doc_key="evergreen", category_id="cat_enterprise")
    service.ingest_text(
        alice, text="临期合同正文。", title="临期",
        doc_key="soon", category_id="", expires_at=soon)
    service.ingest_text(
        alice, text="过期合同正文。", title="过期",
        doc_key="expired", category_id="", expires_at="2020-01-01")

    counts = service.status_counts(alice)
    for key in ("documents", "chunks", "categories",
                "expired", "expiring"):
        assert isinstance(counts[key], int), key
    assert counts["expired"] == 1
    assert counts["expiring"] == 1
    # 过期文档默认不可见，不计入 documents（与列表口径一致）
    assert counts["documents"] == 2
    assert counts["chunks"] >= 2
    assert counts["categories"] >= 1
