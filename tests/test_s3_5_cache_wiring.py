"""S3-5 厂商 prompt caching 接线回归（全部桩响应，不真调厂商）。

覆盖：
* ``_usage_breakdown`` 逐厂商 usage 归一（四元：总输入/输出/缓存读/缓存写）；
* ``usage_meter`` 四元累加与 snapshot；
* 账本新列写入/汇总 + 老库（无缓存列）打开不报错、老行按 0 读；
* ``BillingEngine`` 缓存定价比率（评估口径：读多为 0.1×、DeepSeek
  1/50、Anthropic 写 1.25×）；
* Anthropic ``cache_control`` 断点只落在静态前缀末尾、动态段不带断点、
  边界未知时不打断点；AnthropicProvider.chat 桩客户端验证请求体；
* OpenAI ``prompt_cache_key``：官方端点透传、本地兼容端点不透传、
  session_id 优先；
* LRU 潜伏缺陷回归：反复更新同一键 ``order`` 不得重复膨胀。
"""

from __future__ import annotations

import sqlite3

import pytest

from src.ai.economy import BillingEngine
from src.ai.providers import (
    AnthropicProvider,
    _anthropic_system_blocks,
    _prompt_cache_key,
    _usage_breakdown,
    _usage_counts,
)
from src.ai.usage_meter import meter_scope, report_usage, snapshot
from src.gateway import account_usage
from src.performance.cache import LRUCache


# ---------------------------------------------------------------- breakdown


def test_breakdown_openai_cached_tokens():
    usage = {
        "prompt_tokens": 1000,
        "completion_tokens": 50,
        "prompt_tokens_details": {"cached_tokens": 800},
    }
    assert _usage_breakdown(usage) == (1000, 50, 800, 0)
    # 兼容二元口径不变
    assert _usage_counts(usage) == (1000, 50)


def test_breakdown_xai_input_tokens_details():
    usage = {
        "prompt_tokens": 500,
        "completion_tokens": 10,
        "input_tokens_details": {"cached_tokens": 400},
    }
    assert _usage_breakdown(usage) == (500, 10, 400, 0)


def test_breakdown_deepseek_hit_tokens():
    usage = {
        "prompt_tokens": 1000,
        "completion_tokens": 50,
        "prompt_cache_hit_tokens": 900,
        "prompt_cache_miss_tokens": 100,
    }
    assert _usage_breakdown(usage) == (1000, 50, 900, 0)


def test_breakdown_anthropic_input_excludes_cache():
    usage = {
        "input_tokens": 100,
        "output_tokens": 50,
        "cache_read_input_tokens": 800,
        "cache_creation_input_tokens": 100,
    }
    # Anthropic 的 input_tokens 不含缓存部分：总输入必须三者相加
    assert _usage_breakdown(usage) == (1000, 50, 800, 100)


def test_breakdown_google_cached_content():
    usage = {
        "prompt_token_count": 1000,
        "candidates_token_count": 50,
        "cached_content_token_count": 700,
    }
    assert _usage_breakdown(usage) == (1000, 50, 700, 0)


def test_breakdown_no_cache_fields_is_zero_not_estimated():
    assert _usage_breakdown({"prompt_tokens": 10, "completion_tokens": 2}) == (
        10,
        2,
        0,
        0,
    )
    assert _usage_breakdown(None) == (0, 0, 0, 0)


def test_breakdown_sdk_object_form():
    class Usage:
        prompt_tokens = 300
        completion_tokens = 30
        prompt_tokens_details = {"cached_tokens": 128}

    assert _usage_breakdown(Usage()) == (300, 30, 128, 0)


# ---------------------------------------------------------------- usage meter


def test_meter_four_way_accounting():
    with meter_scope():
        report_usage("m1", 1000, 50, cache_read=800, cache_write=100)
        report_usage("m1", 500, 20, cache_read=400)
        snap = snapshot()
    assert snap["tokens_in"] == 1500
    assert snap["tokens_out"] == 70
    assert snap["tokens_cache_read"] == 1200
    assert snap["tokens_cache_write"] == 100
    assert snap["calls"] == 2


def test_meter_legacy_callers_default_zero_cache():
    with meter_scope():
        report_usage("m1", 10, 5)
        snap = snapshot()
    assert snap["tokens_cache_read"] == 0
    assert snap["tokens_cache_write"] == 0


# ---------------------------------------------------------------- ledger


@pytest.fixture()
def usage_db(tmp_path, monkeypatch):
    monkeypatch.setenv("LIUHAO_ACCOUNT_USAGE_DB", str(tmp_path / "usage.sqlite3"))
    account_usage._initialised.clear()
    yield tmp_path
    account_usage._initialised.clear()


def test_ledger_records_and_sums_cache_tokens(usage_db):
    assert account_usage.record_usage(
        actor="root",
        key_owner="root",
        model="claude-x",
        tokens_in=1000,
        tokens_out=50,
        tokens_cache_read=800,
        tokens_cache_write=100,
        correlation_id="c-cache-1",
        estimated=False,
    )
    summary = account_usage.usage_summary("root", include_callers=True)
    assert summary["tokens_cache_read"] == 800
    assert summary["tokens_cache_write"] == 100
    events = account_usage.usage_events("root", include_callers=True)
    assert events["events"][0]["tokens_cache_read"] == 800
    assert events["events"][0]["tokens_cache_write"] == 100


def test_ledger_old_schema_db_opens_and_reads_zero_cache(usage_db, tmp_path):
    """老库（S3-5 之前的表结构、无缓存列）打开必须自动补列且老行可读。"""
    path = tmp_path / "usage.sqlite3"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE account_usage_events ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,"
        " actor TEXT NOT NULL, key_owner TEXT NOT NULL,"
        " model TEXT NOT NULL DEFAULT '', tokens_in INTEGER NOT NULL DEFAULT 0,"
        " tokens_out INTEGER NOT NULL DEFAULT 0,"
        " estimated INTEGER NOT NULL DEFAULT 1, session_id TEXT NOT NULL DEFAULT '',"
        " correlation_id TEXT NOT NULL DEFAULT '')"
    )
    conn.execute(
        "INSERT INTO account_usage_events (created_at, actor, key_owner, model,"
        " tokens_in, tokens_out) VALUES ('2026-11-01T00:00:00+00:00', 'root',"
        " 'root', 'old-model', 100, 10)"
    )
    conn.commit()
    conn.close()
    summary = account_usage.usage_summary("root", include_callers=True)
    assert summary["tokens_in"] == 100
    assert summary["tokens_cache_read"] == 0
    assert summary["tokens_cache_write"] == 0
    # 补列后新行可写缓存量
    assert account_usage.record_usage(
        actor="root",
        key_owner="root",
        model="claude-x",
        tokens_in=10,
        tokens_out=1,
        tokens_cache_read=9,
        correlation_id="c-after-migration",
        estimated=False,
    )


# ---------------------------------------------------------------- pricing


def test_billing_cache_read_default_ratio():
    engine = BillingEngine({"gpt-x": {"input": 10.0, "output": 20.0}})
    # 1000 总输入 = 900 缓存读(0.1×) + 100 未缓存；输出 0
    cost = engine.estimate_cost("gpt-x", 1000, 0, cache_read=900)
    assert cost == pytest.approx(100 / 1000 * 10.0 + 900 / 1000 * 1.0)


def test_billing_deepseek_read_ratio():
    engine = BillingEngine({"deepseek-chat": {"input": 10.0, "output": 10.0}})
    cost = engine.estimate_cost("deepseek-chat", 1000, 0, cache_read=1000)
    assert cost == pytest.approx(1000 / 1000 * 10.0 / 50.0)


def test_billing_anthropic_write_ratio():
    engine = BillingEngine({"claude-x": {"input": 10.0, "output": 10.0}})
    cost = engine.estimate_cost("claude-x", 1000, 0, cache_write=1000)
    assert cost == pytest.approx(1000 / 1000 * 10.0 * 1.25)


def test_billing_no_cache_matches_legacy_price():
    engine = BillingEngine({"m": 10.0})
    assert engine.estimate_cost("m", 100, 50) == pytest.approx(150 / 1000 * 10.0)


# ---------------------------------------------------------------- anthropic


def test_anthropic_blocks_breakpoint_at_static_prefix_end():
    blocks = _anthropic_system_blocks("STATIC" + "\n\n动态画像段", "STATIC")
    assert blocks is not None
    assert blocks[0]["text"] == "STATIC"
    assert blocks[0]["cache_control"] == {"type": "ephemeral"}
    # 动态段单独成块且绝不带断点
    assert "cache_control" not in blocks[1]
    assert "动态画像段" in blocks[1]["text"]


def test_anthropic_blocks_no_breakpoint_without_known_boundary():
    assert _anthropic_system_blocks("任意 system", "") is None
    assert _anthropic_system_blocks("不以静态前缀开头", "STATIC") is None


class _FakeAnthropicClient:
    def __init__(self):
        self.calls = []
        self.messages = self

    def create(self, **params):
        self.calls.append(params)

        class Usage:
            input_tokens = 100
            output_tokens = 20
            cache_read_input_tokens = 800
            cache_creation_input_tokens = 0

        class Response:
            usage = Usage()
            content = [{"type": "text", "text": "ok"}]

        return Response()


def test_anthropic_chat_sends_cache_control_and_notes_cache_usage():
    provider = AnthropicProvider("anthropic", "claude-x", api_key="sk-test")
    fake = _FakeAnthropicClient()
    provider._client = fake
    with meter_scope():
        text = provider.chat(
            [
                {"role": "system", "content": "STATIC\n\n动态段"},
                {"role": "user", "content": "hi"},
            ],
            static_system_prefix="STATIC",
        )
        snap = snapshot()
    assert text == "ok"
    params = fake.calls[0]
    assert params["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert params["system"][0]["text"] == "STATIC"
    assert "cache_control" not in params["system"][1]
    assert params["messages"] == [{"role": "user", "content": "hi"}]
    # 四元记账：总输入 = 100 + 800 读 + 0 写
    assert snap["tokens_in"] == 900
    assert snap["tokens_cache_read"] == 800


# ---------------------------------------------------------------- cache key


def test_prompt_cache_key_official_endpoint_prefix_hash():
    messages = [{"role": "system", "content": "SYS"}]
    key1 = _prompt_cache_key(messages, {}, "https://api.openai.com/v1")
    key2 = _prompt_cache_key(messages, {}, None)
    assert key1 and key1.startswith("jarvis-")
    assert key1 == key2  # 同前缀稳定同 key


def test_prompt_cache_key_session_and_explicit_priority():
    messages = [{"role": "system", "content": "SYS"}]
    assert (
        _prompt_cache_key(messages, {"session_id": "s1"}, "https://api.x.ai/v1")
        == "jarvis-s1"
    )
    assert (
        _prompt_cache_key(messages, {"prompt_cache_key": "k"}, "http://localhost:1")
        == "k"
    )


def test_prompt_cache_key_not_sent_to_local_compat_endpoint():
    messages = [{"role": "system", "content": "SYS"}]
    assert _prompt_cache_key(messages, {}, "http://localhost:11434/v1") is None


# ---------------------------------------------------------------- LRU fix


def test_lru_repeated_update_does_not_duplicate_order():
    cache = LRUCache(max_size=3)
    for i in range(10):
        cache.put("k", f"v{i}")
    assert cache.order == ["k"]
    assert len(cache.cache) == 1
    assert cache.get("k") == "v9"


def test_lru_eviction_after_updates_keeps_order_consistent():
    cache = LRUCache(max_size=2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 3)  # 更新已有键：a 变最新，order 不得出现两个 a
    assert cache.order == ["b", "a"]
    cache.put("c", 4)  # 淘汰 LRU = b
    assert cache.get("b") is None
    assert cache.get("a") == 3
    assert sorted(cache.order) == ["a", "c"]
