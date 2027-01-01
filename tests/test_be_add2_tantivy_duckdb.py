"""be-add2 分片 C：tantivy 知识库/会话检索 + duckdb 用量分析真装入。

口径：
* SQLite 是唯一账本；tantivy 是知识库词法检索权威（可用时），
  FTS5 是会话检索权威 + 知识库降级面，两者都是可重建派生索引，
  不双写真相。索引按 Space（知识库）/ owner（会话）物理隔离，
  候选回 SQLite 按可见性/Space 交集过滤，跨 Space 不可见。
* duckdb 是 extra 分档的只读分析引擎：行经既有权限过滤读路径
  取得，duckdb 内存连接只做聚合、Space 在 SQL 内再过滤，
  不写账本、不立第二账本；未装 extra 如实 unavailable。
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

tantivy = pytest.importorskip("tantivy")
duckdb = pytest.importorskip("duckdb")


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_KNOWLEDGE_ENTERPRISE_DB", str(tmp_path / "kb.sqlite3"))
    monkeypatch.setenv(
        "JARVIS_KNOWLEDGE_MEMORY_DB", str(tmp_path / "memory.sqlite3"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_FILES_DIR", str(tmp_path / "files"))
    monkeypatch.delenv("JARVIS_KNOWLEDGE_TANTIVY_DIR", raising=False)
    return tmp_path


def _viewer(space_id):
    from src.ai.knowledge.service import Viewer

    return Viewer("alice", ("alice",), False, space_id=space_id)


def test_tantivy_knowledge_chinese_english_and_space_negative():
    from src.ai.knowledge import service

    a = _viewer("space-a")
    b = _viewer("space-b")
    service.ingest_text(
        a, text="贾维斯企业知识库支持中文全文检索与 budget report 汇总。",
        title="检索说明", doc_key="guide", category_id="",
        visibility="enterprise")
    service.ingest_text(
        b, text="另一空间的中文全文检索与 budget report 秘密资料。",
        title="秘密说明", doc_key="guide", category_id="",
        visibility="enterprise")

    found_zh = service.search(a, "全文检索")
    assert found_zh["retrieval"]["mode"] == "tantivy_bm25"
    assert found_zh["count"] == 1
    assert found_zh["hits"][0]["space_id"] == "space-a"
    assert "全文检索" in found_zh["hits"][0]["excerpt"]

    found_en = service.search(a, "budget")
    assert found_en["retrieval"]["mode"] == "tantivy_bm25"
    assert found_en["count"] == 1
    assert found_en["hits"][0]["space_id"] == "space-a"

    # Space 负测：B 空间只见自己的同词文档，绝不见 A 的。
    found_b = service.search(b, "全文检索")
    assert found_b["count"] == 1
    assert found_b["hits"][0]["space_id"] == "space-b"
    assert "秘密" in found_b["hits"][0]["excerpt"]

    # list_documents 的 q 排名同走 tantivy 权威。
    listing = service.list_documents(a, q="全文检索")
    assert listing["total"] == 1
    assert listing["retrieval"]["mode"] == "tantivy_bm25"

    status = service.status_counts(a)
    assert status["retrieval"]["engine"] == "tantivy"
    assert status["retrieval"]["available"] is True


def test_tantivy_knowledge_delete_sync_and_rebuild(tmp_path):
    from src.ai.knowledge import service

    a = _viewer("space-a")
    created = service.ingest_text(
        a, text="待删除的独特词组紫色河马在草原奔跑。",
        title="删除同步", doc_key="del", category_id="",
        visibility="enterprise")
    assert service.search(a, "紫色河马")["count"] == 1
    service.delete_document(a, created["id"])
    gone = service.search(a, "紫色河马")
    assert gone["count"] == 0

    # 索引目录被清（重建路径）：下一次检索按账本重建仍命中。
    created2 = service.ingest_text(
        a, text="重建后仍可检索的橙色鲸鱼资料。",
        title="重建", doc_key="rebuild", category_id="",
        visibility="enterprise")
    assert service.search(a, "橙色鲸鱼")["count"] == 1
    import shutil

    index_root = tmp_path / "tantivy_kb"
    assert index_root.is_dir()
    shutil.rmtree(index_root)
    rebuilt = service.search(a, "橙色鲸鱼")
    assert rebuilt["retrieval"]["mode"] == "tantivy_bm25"
    assert rebuilt["count"] == 1
    assert rebuilt["hits"][0]["document_id"] == created2["id"]


def test_tantivy_conversation_search_owner_isolation(tmp_path):
    from src.ai.conversation_store import ConversationStore

    store = ConversationStore(str(tmp_path / "conv.sqlite3"))
    store.append("jarvis-alice-s1", 1, "user", "我们讨论了中文全文检索方案",
                 owner_principal="alice")
    store.append("jarvis-alice-s1", 1, "assistant", "budget report 已汇总",
                 owner_principal="alice")
    store.append("jarvis-bob-s1", 1, "user", "中文全文检索的另一账号记录",
                 owner_principal="bob")

    found = store.search("alice", "全文检索")
    assert found["mode"] == "tantivy-bigram"
    assert found["degraded"] is False
    assert found["total"] == 1
    assert "alice" in found["results"][0]["snippet"] or \
        "全文检索" in found["results"][0]["snippet"]

    found_en = store.search("alice", "budget")
    assert found_en["mode"] == "tantivy-bigram"
    assert found_en["total"] == 1

    # owner 负测：bob 只见自己的同词记录。
    found_bob = store.search("bob", "全文检索")
    assert found_bob["total"] == 1
    assert "另一账号" in found_bob["results"][0]["snippet"]


def test_duckdb_usage_analytics_aggregation_and_space_filter():
    from src.common.analytics_query import usage_analytics

    rows = [
        {"created_at": "2026-12-18T10:00:00+00:00", "model": "m1",
         "actor": "alice", "space_id": "space-a",
         "tokens_in": 100, "tokens_out": 50, "cost": 0.10},
        {"created_at": "2026-12-18T11:00:00+00:00", "model": "m1",
         "actor": "alice", "space_id": "space-a",
         "tokens_in": 200, "tokens_out": 100, "cost": 0.20},
        {"created_at": "2026-12-19T09:00:00+00:00", "model": "m2",
         "actor": "bot-1", "space_id": "space-a",
         "tokens_in": 10, "tokens_out": 5, "cost": None},
        {"created_at": "2026-12-19T09:30:00+00:00", "model": "m1",
         "actor": "alice", "space_id": "space-b",
         "tokens_in": 999, "tokens_out": 999, "cost": 9.99},
    ]
    result = usage_analytics(rows, space_id="space-a")
    assert result["engine"] == "duckdb"
    assert result["available"] is True
    assert result["calls"] == 3
    assert result["total_tokens"] == 465
    daily = {(r["date"], r["model"]): r for r in result["daily_by_model"]}
    assert daily[("2026-12-18", "m1")]["calls"] == 2
    assert daily[("2026-12-18", "m1")]["total_tokens"] == 450
    assert daily[("2026-12-19", "m2")]["calls"] == 1
    # 未定价行 cost 不按 0 冒充：已知部分与完整性分开报。
    assert result["cost_known_part"] == pytest.approx(0.30)
    assert result["cost_complete"] is False
    # quantile_cont 线性插值：15/150/300 的 p95 = 285。
    assert result["p95_total_tokens"] == pytest.approx(285.0)

    # Space 负测：space-b 只见自己一行。
    other = usage_analytics(rows, space_id="space-b")
    assert other["calls"] == 1
    assert other["total_tokens"] == 1998


def test_license_inventory_frontend_caliber():
    spec = importlib.util.spec_from_file_location(
        "license_inventory", ROOT / "scripts" / "license_inventory.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    pins = mod.parse_requirements()
    sbom = mod.parse_sbom()
    committed = json.loads(
        (ROOT / "compliance" / "LICENSE-INVENTORY.json").read_text(
            encoding="utf-8"))
    # 前端 npm 组件（generate_sbom FRONTEND_COMPONENTS 单一真相）
    # 必须进 license_inventory 口径，守卫才绿。
    assert mod.check_drift(pins, sbom, committed) == []
    frontend = mod.frontend_components()
    assert len(frontend) == 24  # FRONTEND_COMPONENTS 现表（曾 13，扩表后同步）
    assert len(sbom) == (
        len(pins) + len(mod.NATIVE_COMPONENTS)
        + len(mod.ported_components())
        + len(mod.dual_engine_components()) + len(frontend)
        + len(mod.DEV_GATE_COMPONENTS) + len(mod.trimmed_components())
        + len(mod.oss_face_components()))
    # 合成漂移：frontend 缺项/版本漂移/未登记多出都报。
    base = {**pins, **mod.NATIVE_COMPONENTS, **mod.ported_components(),
            **mod.dual_engine_components(), **frontend,
            **mod.DEV_GATE_COMPONENTS, **mod.trimmed_components(),
            **mod.oss_face_components()}
    assert mod.check_drift(pins, base, committed) == []
    missing = dict(base)
    missing.pop(next(iter(frontend)))
    assert mod.check_drift(pins, missing, committed) != []
