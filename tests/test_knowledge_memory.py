"""
Tests for MemoryManager with Mem0 integration
"""
import inspect
import pytest
import os
import subprocess
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.knowledge import memory as _memory_module
from src.knowledge.memory import (
    MemoryManager,
    MemoryItem,
    KnowledgeMemoryTier,
    InMemoryBackend,
    Mem0Backend,
    create_memory_manager,
)


def _clear_memory_file(name):
    """Remove one memory file from wherever this session is directed to write.

    Was ``os.path.join('memory_data', name)`` -- a CWD-relative path, so the
    process CWD (the repository root) decided where the delete landed. Two
    problems, both measured on 2026-10-04:

    1. It deleted a real repository file, not test scratch.
    2. The host's delete guard (a ``sitecustomize.py`` shim that patches
       ``os.remove``) raises ``SystemExit(1)`` once a turn has accumulated 50
       deletions. A ``SystemExit`` inside ``setup_method``/``teardown_method``
       corrupts pytest's fixture finalizer stack, which makes the session
       ``tmp_path_factory`` hand the SAME directory to every later test. In a
       full run that turned into 28 unrelated failures and 16 errors.

    Resolving the directory the same way the code under test does
    (``MEMORY_PERSIST_DIR``, defaulted) keeps this aligned with the backend
    instead of guessing a second path. ``unlink(missing_ok=True)`` also drops
    the exists() check that made the TOCTOU window possible.

    Module level, not a class attribute: a ``staticmethod`` referenced from a
    class body would still bind on ``self`` when reached through an instance.
    """
    import os
    persist_dir = os.getenv("MEMORY_PERSIST_DIR", "memory_data")
    os.makedirs(persist_dir, exist_ok=True)
    (Path(persist_dir) / name).unlink(missing_ok=True)
    # 后端现落哈希文件名（面2实测：只清旧名致跨测污染 4 红）
    import hashlib
    user = name.removesuffix("_memories.json")
    digest = hashlib.sha256(user.encode("utf-8")).hexdigest()
    (Path(persist_dir) / f"{digest}_memories.json").unlink(missing_ok=True)


class TestInMemoryBackend:
    """Test the in-memory fallback backend"""

    def setup_method(self):
        self.backend = InMemoryBackend(user_id="test_user")
        self.user_id = "test_user"
        _clear_memory_file("test_user_memories.json")

    def teardown_method(self):
        _clear_memory_file("test_user_memories.json")

    def test_add_and_get(self):
        item = MemoryItem(
            content="Test memory",
            tier=KnowledgeMemoryTier.SEMANTIC,
            user_id=self.user_id
        )
        memory_id = self.backend.add(item)
        assert memory_id == item.id

        retrieved = self.backend.get(memory_id, self.user_id)
        assert retrieved is not None
        assert retrieved.content == "Test memory"
        assert retrieved.tier == KnowledgeMemoryTier.SEMANTIC
        assert retrieved.access_count == 1

    def test_search(self):
        # Add multiple items
        items = [
            MemoryItem(content="User likes Python", tier=KnowledgeMemoryTier.SEMANTIC, user_id=self.user_id),
            MemoryItem(content="User dislikes Java", tier=KnowledgeMemoryTier.SEMANTIC, user_id=self.user_id),
            MemoryItem(content="Current task: coding", tier=KnowledgeMemoryTier.WORKING, user_id=self.user_id),
        ]
        for item in items:
            self.backend.add(item)

        # Search
        results = self.backend.search("Python", user_id=self.user_id, limit=5)
        assert len(results) == 1
        assert "Python" in results[0].content

        # Search with tier filter
        results = self.backend.search("coding", user_id=self.user_id, tier=KnowledgeMemoryTier.WORKING)
        assert len(results) == 1
        assert results[0].tier == KnowledgeMemoryTier.WORKING

    def test_update(self):
        item = MemoryItem(content="Original", tier=KnowledgeMemoryTier.SEMANTIC, user_id=self.user_id)
        self.backend.add(item)

        item.content = "Updated"
        item.importance = 0.9
        assert self.backend.update(item) is True

        retrieved = self.backend.get(item.id, self.user_id)
        assert retrieved.content == "Updated"
        assert retrieved.importance == 0.9

    def test_delete(self):
        item = MemoryItem(content="To delete", tier=KnowledgeMemoryTier.SEMANTIC, user_id=self.user_id)
        self.backend.add(item)

        assert self.backend.delete(item.id, self.user_id) is True
        assert self.backend.get(item.id, self.user_id) is None

    def test_get_all(self):
        for tier in [KnowledgeMemoryTier.SEMANTIC, KnowledgeMemoryTier.EPISODIC, KnowledgeMemoryTier.WORKING]:
            item = MemoryItem(content=f"Memory in {tier.value}", tier=tier, user_id=self.user_id)
            self.backend.add(item)

        all_items = self.backend.get_all(user_id=self.user_id)
        assert len(all_items) == 3

        semantic_items = self.backend.get_all(user_id=self.user_id, tier=KnowledgeMemoryTier.SEMANTIC)
        assert len(semantic_items) == 1


class TestMemoryManager:
    """Test the unified MemoryManager"""

    def setup_method(self):
        self.mm = create_memory_manager(user_id="test_manager", use_mem0=False)
        _clear_memory_file("test_manager_memories.json")

    def teardown_method(self):
        _clear_memory_file("test_manager_memories.json")

    def test_remember_and_recall(self):
        mem_id = self.mm.remember(
            "Important fact: User's name is Jarvis",
            tier=KnowledgeMemoryTier.SEMANTIC,
            importance=0.95,
            tags=["identity", "critical"]
        )
        assert mem_id is not None

        results = self.mm.recall("Jarvis", limit=5)
        assert len(results) >= 1
        assert any("Jarvis" in r.content for r in results)

    def test_tier_operations(self):
        # Add to different tiers
        self.mm.remember("Working memory item", tier=KnowledgeMemoryTier.WORKING)
        self.mm.remember("Episodic memory item", tier=KnowledgeMemoryTier.EPISODIC)
        self.mm.remember("Semantic memory item", tier=KnowledgeMemoryTier.SEMANTIC)

        working = self.mm.get_tier_memories(KnowledgeMemoryTier.WORKING)
        episodic = self.mm.get_tier_memories(KnowledgeMemoryTier.EPISODIC)
        semantic = self.mm.get_tier_memories(KnowledgeMemoryTier.SEMANTIC)

        assert len(working) == 1
        assert len(episodic) == 1
        assert len(semantic) == 1

    def test_get_stats(self):
        self.mm.remember("Item 1", tier=KnowledgeMemoryTier.SEMANTIC)
        self.mm.remember("Item 2", tier=KnowledgeMemoryTier.SEMANTIC)
        self.mm.remember("Item 3", tier=KnowledgeMemoryTier.EPISODIC)

        stats = self.mm.get_stats()
        assert stats["total"] == 3
        assert stats["by_tier"]["semantic"] == 2
        assert stats["by_tier"]["episodic"] == 1

    def test_no_local_consolidation_surface(self):
        # 记忆整理唯一权威在 kernels/memory 睡眠整理；此处手写晋升面已删。
        assert not hasattr(self.mm, "consolidate")

    def test_export_memories(self):
        self.mm.remember("Export test", tier=KnowledgeMemoryTier.SEMANTIC, tags=["export"])
        exported = self.mm.export_memories()

        assert len(exported) >= 1
        assert exported[0]["content"] == "Export test"
        assert "semantic" in exported[0]["tier"]

    def test_forget(self):
        mem_id = self.mm.remember("To be forgotten", tier=KnowledgeMemoryTier.SEMANTIC)
        assert self.mm.forget(mem_id) is True
        assert self.mm.get_memory(mem_id) is None


class TestMemoryItem:
    """Test MemoryItem dataclass"""

    def test_to_mem0_format(self):
        item = MemoryItem(
            content="Test content",
            tier=KnowledgeMemoryTier.SEMANTIC,
            importance=0.8,
            tags=["tag1", "tag2"],
            user_id="user123",
            session_id="session456",
            agent_id="agent789"
        )
        mem0_format = item.to_mem0_format()

        assert mem0_format["memory"] == "Test content"
        assert mem0_format["metadata"]["tier"] == "semantic"
        assert mem0_format["metadata"]["importance"] == 0.8
        assert mem0_format["metadata"]["tags"] == ["tag1", "tag2"]
        assert mem0_format["metadata"]["user_id"] == "user123"

    def test_from_mem0_result(self):
        result = {
            "id": "mem-123",
            "memory": "Restored memory",
            "metadata": {
                "tier": "episodic",
                "importance": 0.7,
                "tags": ["restored"],
                "user_id": "user123",
                "session_id": "session456",
                "agent_id": "agent789",
                "access_count": 5,
            }
        }
        item = MemoryItem.from_mem0_result(result)

        assert item.id == "mem-123"
        assert item.content == "Restored memory"
        assert item.tier == KnowledgeMemoryTier.EPISODIC
        assert item.importance == 0.7
        assert item.tags == ["restored"]
        assert item.access_count == 5


class TestMem0IsNotImportedOnTheDefaultPath:
    """钉住"用 ``use_mem0=False`` 的人不该为 mem0 付导入成本"。

    mem0 → qdrant_client/openai 这条链在冷进程里曾要 6 秒以上，而目标执行与
    员工默认路径都传 ``use_mem0=False``：付了钱却不用那个后端。断言必须放在
    **全新子进程**里——本进程其它用例可能已经导入过 mem0，同进程断言会假绿。
    """

    def test_importing_memory_and_goal_graph_does_not_pull_mem0(self):
        code = (
            "import sys\n"
            "import src.knowledge.memory as memory\n"
            "memory.create_memory_manager(user_id='probe', use_mem0=False)\n"
            "import src.ai.goal_task_graph  # noqa: F401\n"
            "for name in ('mem0', 'qdrant_client', 'openai'):\n"
            "    assert name not in sys.modules, f'{name} was imported'\n"
            "print('ok')\n"
        )
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=180,
        )
        assert result.returncode == 0, result.stderr


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

# ---------------------------------------------------------------------------
# Mem0 2.2.1 适配契约（P0-1，global17 报告 F1）
#
# 背景：旧适配 search/get_all 传顶层 user_id= + limit=、delete 传
# user_id=，与锁定版 mem0ai==2.2.1 签名脱节，翻 use_mem0 即崩；
# 默认配置硬编码 OpenAI 云、遥测未关。下面用签名与 2.2.1 一致的
# FakeMemory 钉住调用参数（传错 kwarg 会直接 TypeError），不真连云；
# 另有子进程用例在真装了 mem0ai 时钉真实签名 + 遥测 egress。
# ---------------------------------------------------------------------------



class _FakeMem0Memory:
    """mem0ai 2.2.1 ``Memory`` 的签名替身：参数名/关键字形态逐一对齐。"""

    instances = []
    from_config_calls = []

    def __init__(self, config):
        self.config = config
        self.calls = []
        self.store = {}
        _FakeMem0Memory.instances.append(self)

    @classmethod
    def from_config(cls, config_dict):
        # 记录构造瞬间遥测 env：适配层必须在构造前已写死 false
        cls.from_config_calls.append(
            (config_dict, os.environ.get("MEM0_TELEMETRY"))
        )
        return cls(config_dict)

    def add(self, messages, *, user_id=None, agent_id=None, run_id=None,
            metadata=None, infer=True):
        self.calls.append(("add", messages, user_id, metadata))
        memory_id = f"mem-{len(self.store) + 1}"
        self.store[memory_id] = {
            "id": memory_id,
            "memory": messages[0]["content"],
            "user_id": user_id,
            "metadata": dict(metadata or {}),
        }
        return {"results": [{"id": memory_id, "memory": messages[0]["content"],
                             "event": "ADD"}]}

    def search(self, query, *, top_k=20, filters=None, threshold=0.1,
               rerank=False, **kwargs):
        assert not kwargs, f"search 收到 2.2.1 不认的参数: {kwargs}"
        self.calls.append(("search", query, top_k, filters))
        rows = [r for r in self.store.values()
                if r["user_id"] == (filters or {}).get("user_id")]
        return {"results": rows[:top_k]}

    def get_all(self, *, filters=None, top_k=20, **kwargs):
        assert not kwargs, f"get_all 收到 2.2.1 不认的参数: {kwargs}"
        self.calls.append(("get_all", filters, top_k))
        rows = [r for r in self.store.values()
                if r["user_id"] == (filters or {}).get("user_id")]
        return {"results": rows[:top_k]}

    def get(self, memory_id):
        self.calls.append(("get", memory_id))
        return self.store.get(memory_id)

    def delete(self, memory_id):
        self.calls.append(("delete", memory_id))
        self.store.pop(memory_id, None)
        return {"message": "Memory deleted successfully!"}


_EXPLICIT_CONFIG = {
    "llm": {"provider": "ollama", "config": {"model": "local-llm"}},
    "embedder": {"provider": "ollama", "config": {"model": "local-embed"}},
    "vector_store": {"provider": "qdrant",
                     "config": {"collection_name": "t", "path": "/tmp/q"}},
    "version": "v1.1",
}


@pytest.fixture
def fake_mem0(monkeypatch):
    _FakeMem0Memory.instances = []
    _FakeMem0Memory.from_config_calls = []
    monkeypatch.setattr(_memory_module, "_mem0", lambda: _FakeMem0Memory)
    return _FakeMem0Memory


class TestMem0AdapterContract221:
    def test_search_get_all_delete_use_filters_and_top_k(self, fake_mem0):
        backend = Mem0Backend(config=dict(_EXPLICIT_CONFIG), user_id="u1")
        item = MemoryItem(content="likes tea", tier=KnowledgeMemoryTier.SEMANTIC,
                          user_id="u1")
        memory_id = backend.add(item)
        # add 返回 dict{"results":[...]}，id 必须取到真 id 而非本地回落
        assert memory_id == "mem-1"

        found = backend.search("tea", user_id="u1", limit=5,
                               tier=KnowledgeMemoryTier.SEMANTIC,
                               filters={"user_id": "someone-else"})
        assert [i.id for i in found] == ["mem-1"]
        assert found[0].user_id == "u1"

        all_items = backend.get_all(user_id="u1", limit=7)
        assert [i.id for i in all_items] == ["mem-1"]

        assert backend.get(memory_id, user_id="u1").content == "likes tea"
        # 跨用户读/删都被本层归属核对挡住，上游 delete 不被调用
        assert backend.get(memory_id, user_id="u2") is None
        assert backend.delete(memory_id, user_id="u2") is False
        assert backend.delete(memory_id, user_id="u1") is True

        calls = fake_mem0.instances[0].calls
        # search：作用域走 filters、本层 user_id 覆盖调用方同名键、top_k
        assert ("search", "tea", 5,
                {"user_id": "u1", "tier": "semantic"}) in calls
        assert ("get_all", {"user_id": "u1"}, 7) in calls
        # delete 只传 memory_id 一个参数（且只删了一次）
        assert [c for c in calls if c[0] == "delete"] == [("delete", "mem-1")]

    def test_telemetry_forced_off_before_construction(self, fake_mem0,
                                                        monkeypatch):
        monkeypatch.setenv("MEM0_TELEMETRY", "true")
        Mem0Backend(config=dict(_EXPLICIT_CONFIG), user_id="u1")
        assert os.environ["MEM0_TELEMETRY"] == "false"
        # 构造 Memory 的瞬间 env 已是 false（不是构造后才关）
        assert fake_mem0.from_config_calls[0][1] == "false"

    def test_no_config_fails_closed_without_cloud_default(self, fake_mem0,
                                                           monkeypatch):
        for name in ("JARVIS_MEM0_LLM_PROVIDER", "JARVIS_MEM0_LLM_MODEL",
                     "JARVIS_MEM0_EMBEDDER_PROVIDER",
                     "JARVIS_MEM0_EMBEDDER_MODEL", "OPENAI_API_KEY"):
            monkeypatch.delenv(name, raising=False)
        with pytest.raises(RuntimeError, match="fail-closed"):
            Mem0Backend(user_id="u1")
        # 没配置就不许构造上游 Memory（更不许静默连 OpenAI 云）
        assert fake_mem0.from_config_calls == []

    def test_partial_env_config_also_fails_closed(self, fake_mem0,
                                                  monkeypatch):
        monkeypatch.setenv("JARVIS_MEM0_LLM_PROVIDER", "ollama")
        monkeypatch.setenv("JARVIS_MEM0_LLM_MODEL", "local-llm")
        monkeypatch.delenv("JARVIS_MEM0_EMBEDDER_PROVIDER", raising=False)
        monkeypatch.delenv("JARVIS_MEM0_EMBEDDER_MODEL", raising=False)
        with pytest.raises(RuntimeError, match="JARVIS_MEM0_EMBEDDER"):
            Mem0Backend(user_id="u1")
        assert fake_mem0.from_config_calls == []

    def test_env_config_builds_local_ollama_config(self, fake_mem0,
                                                   monkeypatch):
        monkeypatch.setenv("JARVIS_MEM0_LLM_PROVIDER", "ollama")
        monkeypatch.setenv("JARVIS_MEM0_LLM_MODEL", "qwen-local")
        monkeypatch.setenv("JARVIS_MEM0_EMBEDDER_PROVIDER", "ollama")
        monkeypatch.setenv("JARVIS_MEM0_EMBEDDER_MODEL", "nomic-embed-text")
        monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
        monkeypatch.setenv("JARVIS_MEM0_QDRANT_PATH", "/tmp/jarvis-qdrant")
        backend = Mem0Backend(user_id="u1")
        config = backend.config
        assert config["llm"] == {
            "provider": "ollama",
            "config": {"model": "qwen-local",
                       "ollama_base_url": "http://127.0.0.1:11434"},
        }
        assert config["embedder"]["provider"] == "ollama"
        assert config["embedder"]["config"]["model"] == "nomic-embed-text"
        assert config["vector_store"]["config"]["path"] == "/tmp/jarvis-qdrant"
        assert "openai" not in repr(config).lower()

    def test_use_mem0_defaults_off_everywhere(self, monkeypatch, tmp_path):
        # 面2：默认 None=配置齐自动开；未配置仍关且不探测 mem0
        assert inspect.signature(
            create_memory_manager).parameters["use_mem0"].default is None
        assert inspect.signature(
            MemoryManager.__init__).parameters["use_mem0"].default is None
        for name in _memory_module._MEM0_REQUIRED_ENV:
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("MEMORY_PERSIST_DIR", str(tmp_path))

        def _must_not_probe():
            raise AssertionError("默认路径不许探测/导入 mem0")

        monkeypatch.setattr(_memory_module, "_mem0", _must_not_probe)
        manager = create_memory_manager(user_id="default-off")
        assert isinstance(manager.backend, InMemoryBackend)
        assert isinstance(MemoryManager(user_id="default-off").backend,
                          InMemoryBackend)


class TestMem0RealSignatureAndTelemetryEgress:
    """真装了 mem0ai 时，在子进程钉 2.2.1 真实签名 + 遥测不出网。

    子进程里先把 socket connect 封死、把 MEM0_TELEMETRY 设成 true，
    再走适配层 ``_mem0()`` 导入：导入期必须已把遥测写死 false，
    全程零出网连接。未装 mem0ai 时只断言 env 被写死 false。
    """

    def test_real_mem0_signature_and_no_telemetry_egress(self):
        code = (
            "import os, socket, inspect, json\n"
            "os.environ['MEM0_TELEMETRY'] = 'true'\n"
            "def _guard(self, addr, *a, **k):\n"
            "    raise AssertionError(f'egress attempt: {addr}')\n"
            "socket.socket.connect = _guard\n"
            "import src.knowledge.memory as memory\n"
            "cls = memory._mem0()\n"
            "assert os.environ['MEM0_TELEMETRY'] == 'false', os.environ.get('MEM0_TELEMETRY')\n"
            "out = {'installed': cls is not None}\n"
            "if cls is not None:\n"
            "    import importlib.metadata as md\n"
            "    out['version'] = md.version('mem0ai')\n"
            "    out['params'] = {n: list(inspect.signature(getattr(cls, n)).parameters)\n"
            "                     for n in ('search', 'get_all', 'delete', 'get', 'add')}\n"
            "    import mem0.memory.telemetry as telemetry\n"
            "    out['telemetry_const'] = telemetry.MEM0_TELEMETRY\n"
            "print(json.dumps(out))\n"
        )
        root = Path(__file__).resolve().parents[1]
        env = dict(os.environ, MEM0_TELEMETRY="true")
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(root), capture_output=True, text=True, timeout=180,
            env=env,
        )
        assert result.returncode == 0, result.stderr
        import json as _json
        out = _json.loads(result.stdout.strip().splitlines()[-1])
        if not out["installed"]:
            pytest.skip("mem0ai 未安装，只验了遥测 env 写死")
        assert out["version"] == "2.2.1"
        assert out["telemetry_const"] is False
        params = out["params"]
        assert params["search"][:4] == ["self", "query", "top_k", "filters"]
        assert params["get_all"][:3] == ["self", "filters", "top_k"]
        assert params["delete"] == ["self", "memory_id"]
        assert params["get"] == ["self", "memory_id"]
        assert "user_id" in params["add"]
        assert "metadata" in params["add"]


class TestMem0AutoEnableFace2:
    """面2：模型四件套配置齐自动启用 mem0，未配置/显式关不启用。"""

    def _configure(self, monkeypatch):
        monkeypatch.setenv("JARVIS_MEM0_LLM_PROVIDER", "ollama")
        monkeypatch.setenv("JARVIS_MEM0_LLM_MODEL", "llama3.1")
        monkeypatch.setenv("JARVIS_MEM0_EMBEDDER_PROVIDER", "ollama")
        monkeypatch.setenv("JARVIS_MEM0_EMBEDDER_MODEL", "nomic-embed-text")
        monkeypatch.setenv("JARVIS_MEM0_QDRANT_PATH", "/tmp/jarvis-qdrant")

    def test_configured_auto_enables(self, monkeypatch, fake_mem0):
        self._configure(monkeypatch)
        manager = create_memory_manager(user_id="auto-on")
        assert isinstance(manager.backend, Mem0Backend)

    def test_explicit_false_stays_off_when_configured(
            self, monkeypatch, tmp_path):
        self._configure(monkeypatch)
        monkeypatch.setenv("MEMORY_PERSIST_DIR", str(tmp_path))
        manager = create_memory_manager(user_id="auto-off", use_mem0=False)
        assert isinstance(manager.backend, InMemoryBackend)

    def test_partial_config_stays_off(self, monkeypatch, tmp_path):
        for name in _memory_module._MEM0_REQUIRED_ENV:
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("JARVIS_MEM0_LLM_PROVIDER", "ollama")
        monkeypatch.setenv("MEMORY_PERSIST_DIR", str(tmp_path))
        assert _memory_module.mem0_env_configured() is False
        manager = create_memory_manager(user_id="partial")
        assert isinstance(manager.backend, InMemoryBackend)
