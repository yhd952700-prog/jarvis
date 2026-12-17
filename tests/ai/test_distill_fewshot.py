"""S3-3 蒸馏一期（DISTILL 线）测试。

覆盖：入库两道关（分级过滤 + 脱敏）、范例分类/检索、few-shot 组装与
注入、开关与上限、真删、种子与会话沉淀、评测钩子空实现、网关机主面。

红线断言（必须实跑）：
- 敏感级样本永不进库（库内行数与原始 DB 字节双查）。
- 哨兵字符串（假密钥/假口令）经脱敏后不出现在库内任何字段、
  不出现在注入后的 prompt 里。
- 非轻档路径不注入（老师路径 prompt 逐字不变）。
"""

from __future__ import annotations

import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai import distill as d

SENTINEL_KEY = "sk-SENTINELKEY-9f8e7d6c5b4a"
SENTINEL_PWD = "SENTINEL-Password-Zxqv-12345"


@pytest.fixture()
def store(tmp_path):
    s = d.ExampleStore(db_path=str(tmp_path / "distill.db"))
    yield s
    s.close()


# ── 第一道关：数据分级 ───────────────────────────────────────────


def test_redline_sensitive_never_stored(store, tmp_path):
    marker = "绝密并购底价一千万元"
    for level in ("sensitive", "敏感", "敏感级", "secret", "机密"):
        result = d.ingest_example(
            store, question=marker, answer=marker,
            classification=level, source_id="sens-1",
        )
        assert result["stored"] is False
        assert result["reason"] == "sensitive_never_stored"
    assert store.count() == 0
    # 原始 DB 字节里也不许有敏感原文（不留影子）
    raw = (tmp_path / "distill.db").read_bytes()
    assert marker.encode("utf-8") not in raw


def test_missing_classification_defaults_internal_with_trace(store):
    result = d.ingest_example(store, question="普通问题", answer="普通回答")
    assert result["stored"] is True
    ex = result["example"]
    assert ex["classification"] == d.LEVEL_INTERNAL
    assert ex["classification_assumed"] is True


def test_explicit_levels_kept(store):
    pub = d.ingest_example(store, question="q1", answer="a1", classification="public")
    assert pub["example"]["classification"] == "public"
    assert pub["example"]["classification_assumed"] is False
    internal = d.ingest_example(store, question="q2", answer="a2", classification="内部")
    assert internal["example"]["classification"] == "internal"


# ── 第二道关：脱敏（哨兵断言） ───────────────────────────────────


def test_redline_sentinel_never_in_store_or_prompt(store):
    result = d.ingest_example(
        store,
        question=f"帮我写邮件，我的 key 是 {SENTINEL_KEY}，别外传",
        answer=f"好的，口令是 password: {SENTINEL_PWD}，联系邮箱 boss@example.com，电话 13812345678",
        classification="internal",
        category="email_draft",
        teacher="teacher-claude",
    )
    assert result["stored"] is True
    ex = result["example"]
    assert ex["redactions"] >= 3
    for field, value in ex.items():
        assert SENTINEL_KEY not in str(value), field
        assert SENTINEL_PWD not in str(value), field
        assert "boss@example.com" not in str(value), field
        assert "13812345678" not in str(value), field
    # 注入后的 prompt 里也不许出现哨兵
    block = d.build_fewshot_block(store, "帮我写一封邮件给买家")
    assert block["used"] is True
    assert SENTINEL_KEY not in block["context"]
    assert SENTINEL_PWD not in block["context"]

    class FakeAssistant:
        system_prompt = "BASE"

    fake = FakeAssistant()
    with d.fewshot_prompt(fake, block):
        assert SENTINEL_KEY not in fake.system_prompt
        assert SENTINEL_PWD not in fake.system_prompt
        assert block["context"] in fake.system_prompt
    assert fake.system_prompt == "BASE"  # 调用后恢复原值


def test_sanitize_patterns():
    cleaned, hits = d.sanitize_text(
        "AKIA1234567890ABCDEF 和 Bearer abcdefghij.klmnop 以及 110101199001011234"
    )
    assert hits >= 3
    assert "AKIA" not in cleaned
    assert "110101199001011234" not in cleaned


# ── 分类 / 检索 / 组装 ───────────────────────────────────────────


def test_classify_categories():
    assert d.classify_text("给我一份今天的简报") == "briefing"
    assert d.classify_text("帮我写一封邮件草稿") == "email_draft"
    assert d.classify_text("把这份资料做个摘要") == "summary"
    assert d.classify_text("今天天气怎么样") == "other"
    assert d.CATEGORY_LABELS["briefing"] == "简报"
    assert d.CATEGORY_LABELS["email_draft"] == "邮件草稿"
    assert d.CATEGORY_LABELS["summary"] == "资料摘要"
    assert d.CATEGORY_LABELS["other"] == "其他"


def test_seed_and_retrieve_topk(store):
    out = d.seed_examples(store)
    assert out["stored"] == 4
    assert d.seed_examples(store)["stored"] == 0  # 幂等
    hits = d.retrieve_examples(store, "帮我写一封给买家的邮件草稿", k=1)
    assert len(hits) == 1
    assert hits[0]["category"] == "email_draft"  # 同类别优先
    assert hits[0]["teacher"].startswith("seed:")
    assert hits[0]["source_id"]


def test_fewshot_block_limits_and_truncation_trace(store):
    d.seed_examples(store)
    block = d.build_fewshot_block(store, "给我一份简报", k=3)
    assert block["used"] is True
    assert 1 <= len(block["example_ids"]) <= 3
    tight = d.build_fewshot_block(store, "给我一份简报", k=3, max_chars=300)
    assert tight["used"] is True
    assert tight["truncated"] is True  # 截断留痕
    assert len(tight["context"]) <= 300


def test_fewshot_switch_off_and_empty(store):
    d.seed_examples(store)
    off = d.build_fewshot_block(store, "给我一份简报", enabled=False)
    assert off["used"] is False and off["context"] == ""
    assert d.fewshot_enabled_for(None) is True  # 默认开
    assert d.fewshot_enabled_for({}) is True
    assert d.fewshot_enabled_for({"distill_fewshot_enabled": False}) is False


def test_non_light_path_prompt_unchanged(store):
    """回归：未启用块（非轻档路径的形态）注入后 prompt 逐字不变。"""
    d.seed_examples(store)

    class FakeAssistant:
        system_prompt = "TEACHER-PROMPT"

    fake = FakeAssistant()
    unused = {"used": False, "context": "", "example_ids": [], "truncated": False}
    with d.fewshot_prompt(fake, unused):
        assert fake.system_prompt == "TEACHER-PROMPT"
    assert fake.system_prompt == "TEACHER-PROMPT"


# ── 沉淀 / 真删 / 评测钩子 ───────────────────────────────────────


def test_harvest_conversation_turns(store):
    turns = [
        {"role": "user", "content": "把这段话翻译成英文：你好", "turn": 1},
        {"role": "assistant", "content": "Hello.", "turn": 1},
        {"role": "user", "content": "再见怎么说", "turn": 2},
        {"role": "assistant", "content": "Goodbye.", "turn": 2},
    ]
    out = d.harvest_conversation_turns(store, turns, teacher="teacher-claude")
    assert out == {"pairs": 2, "stored": 2, "rejected": []}
    ex = store.list_examples()[0]
    assert ex["source_kind"] == "conversation"
    assert ex["classification_assumed"] is True  # 会话记录无分级标记 → 内部级留痕
    rejected = d.harvest_conversation_turns(
        store, turns, classification="sensitive"
    )
    assert rejected["stored"] == 0
    assert rejected["rejected"] == ["sensitive_never_stored"] * 2


def test_delete_is_real_delete(store, tmp_path):
    result = d.ingest_example(store, question="待删问题", answer="待删回答")
    ex_id = result["example"]["example_id"]
    assert store.delete(ex_id) is True
    assert store.get(ex_id) is None
    assert store.delete(ex_id) is False  # 已无此行
    conn = sqlite3.connect(str(tmp_path / "distill.db"))
    try:
        (n,) = conn.execute("SELECT COUNT(*) FROM distill_examples").fetchone()
    finally:
        conn.close()
    assert n == 0  # 物理删除，不留影子行


def test_evaluator_hook_is_stub():
    out = d.DistillEvaluator().evaluate(store=None, category="briefing")
    assert out["status"] == "not_implemented"
    assert out["phase"] == "S3-4"


# ── 网关接线口径：非轻档不组装、轻档才组装 ──────────────────────


def test_gateway_helper_grade_gate(store, monkeypatch):
    from src.gateway import chat as chat_mod

    d.seed_examples(store)
    monkeypatch.setattr(d, "get_example_store", lambda: store)
    import src.gateway.a2a as a2a_mod
    monkeypatch.setattr(a2a_mod, "get_account_settings", lambda account: {})

    class Req:
        message = "帮我写一封邮件草稿给买家"

    hard = chat_mod._distill_fewshot_block(Req(), "boss", "hard", True)
    assert hard["used"] is False and hard["context"] == ""
    pinned = chat_mod._distill_fewshot_block(Req(), "boss", "pinned", True)
    assert pinned["used"] is False
    inactive = chat_mod._distill_fewshot_block(Req(), "boss", "light", False)
    assert inactive["used"] is False
    light = chat_mod._distill_fewshot_block(Req(), "boss", "light", True)
    assert light["used"] is True
    assert light["example_ids"]


def test_gateway_helper_switch_off(store, monkeypatch):
    from src.gateway import chat as chat_mod

    d.seed_examples(store)
    monkeypatch.setattr(d, "get_example_store", lambda: store)
    import src.gateway.a2a as a2a_mod
    monkeypatch.setattr(
        a2a_mod, "get_account_settings",
        lambda account: {"distill_fewshot_enabled": False},
    )

    class Req:
        message = "帮我写一封邮件草稿给买家"

    block = chat_mod._distill_fewshot_block(Req(), "boss", "light", True)
    assert block["used"] is False


# ── 机主面（网关） ───────────────────────────────────────────────


def _client(store, root: bool):
    from src.gateway.ai_management import GoalViewer
    from src.gateway.distill import build_router

    viewer = (
        GoalViewer(principal="root", subtree=("root",), is_root=True)
        if root
        else GoalViewer(principal="bob", subtree=("bob",))
    )
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer, store=store))
    return TestClient(app, raise_server_exceptions=False)


def test_gateway_owner_list_and_delete(store):
    d.seed_examples(store)
    client = _client(store, root=True)
    listed = client.get("/v1/distill/examples")
    assert listed.status_code == 200
    body = listed.json()
    assert body["total"] == 4
    ex_id = body["examples"][0]["example_id"]
    detail = client.get(f"/v1/distill/examples/{ex_id}")
    assert detail.status_code == 200
    by_cat = client.get("/v1/distill/examples", params={"category": "briefing"})
    assert by_cat.json()["total"] == 1
    deleted = client.delete(f"/v1/distill/examples/{ex_id}")
    assert deleted.status_code == 200
    assert client.get(f"/v1/distill/examples/{ex_id}").status_code == 404
    assert client.delete(f"/v1/distill/examples/{ex_id}").status_code == 404
    assert store.count() == 3


def test_gateway_non_owner_forbidden(store):
    d.seed_examples(store)
    client = _client(store, root=False)
    assert client.get("/v1/distill/examples").status_code == 403
    ex_id = store.list_examples()[0]["example_id"]
    assert client.delete(f"/v1/distill/examples/{ex_id}").status_code == 403
    assert store.count() == 4  # 非机主删不动
