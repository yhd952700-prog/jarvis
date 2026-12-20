"""Wave 2 P0-5：Bot 选模型接线。

workbench store 的 bots 表 ``model_id`` 的 ``pk:<model_pk>``
引用是 Bot 显式模型事实源（B-13：旧上游模型名/旧配置 id 不再
驱动工作台聊天，员工专用模型唯一权威是 Model Hub 绑定）；
``_bot_model_for_session`` 改读它，不再读 JSON 员工库
``EmployeeStore().get_model(bot_id)``（旧读法下 Bot 选模型改了白改：
workbench 全程不同步 EmployeeStore，且 ``bot-<uuid>`` 不可能命中以
名字为键的员工库）。

验收：
- 建 Bot 设模型 → 发消息 → 实际解析到的模型与 Bot 一致；
- 换模型后下一条消息即用新模型；
- 员工库不再被查（回归防护）。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.ai import jarvis as lh_module
from src.ai.conversation_store import ConversationStore
from src.ai.jarvis import JarvisAssistant
from src.ai.providers import MockProvider
from src.gateway import chat as chat_module
from src.workbench.store import WorkbenchStore

ALICE = "alice"


class _YieldingProvider(MockProvider):
    def __init__(self, tokens, name="test", model="mock-model"):
        super().__init__(name=name, model=model)
        self._tokens = list(tokens)

    def chat_stream(self, messages, **kwargs):
        kwargs.pop("cancel_token", None)
        for tok in self._tokens:
            yield tok

    def chat(self, messages, **kwargs):
        return "".join(self._tokens)


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


@pytest.fixture
def env(monkeypatch, tmp_path, store):
    monkeypatch.setattr(
        "src.workbench.store.get_workbench_store", lambda: store
    )
    # 身份树：alice 为根（subtree 含本人），走主路径而非 owner 回落。
    class _FakeIdentity:
        def subtree_principals(self, principal):
            return [principal]

    monkeypatch.setattr(
        "src.kernels.identity.get_identity_manager", lambda: _FakeIdentity()
    )
    yield store


def _bot(store, **fields):
    fields.setdefault("name", "测试 Bot")
    return store.create_bot(ALICE, fields)


def test_bot_model_reads_workbench_store(env):
    """建 Bot 设模型 → _bot_model_for_session 返回该模型。"""
    bot = _bot(env, model_id="pk:model-1")
    got = chat_module._bot_model_for_session(f"workbench-{bot['id']}", ALICE)
    assert got == "pk:model-1"
    # 旧上游模型名不再驱动工作台聊天（B-13 去回落）。
    legacy = _bot(env, name="旧 Bot", model_id="deepseek-flash")
    assert chat_module._bot_model_for_session(
        f"workbench-{legacy['id']}", ALICE) is None


def test_bot_model_switch_takes_effect_next_message(env):
    """换模型后下一条消息即用新模型（读库实时，无缓存）。"""
    bot = _bot(env, model_id="pk:model-1")
    session = f"workbench-{bot['id']}"
    assert chat_module._bot_model_for_session(session, ALICE) == "pk:model-1"
    env.update_bot([ALICE], bot["id"], {"model_id": "pk:model-2"})
    assert chat_module._bot_model_for_session(session, ALICE) == "pk:model-2"


def test_bot_model_none_when_unset_or_not_workbench(env):
    """未设模型的 Bot / 非工作台会话 → None（回落全局默认）。"""
    bot = _bot(env)
    assert chat_module._bot_model_for_session(
        f"workbench-{bot['id']}", ALICE
    ) is None
    assert chat_module._bot_model_for_session("s-plain", ALICE) is None
    assert chat_module._bot_model_for_session(None, ALICE) is None
    assert chat_module._bot_model_for_session(
        "workbench-does-not-exist", ALICE
    ) is None


def test_employee_store_not_consulted(env, monkeypatch):
    """回归防护：员工库哪怕被破坏，Bot 模型解析也不受影响。"""

    class _BoomStore:
        def __init__(self, *a, **k):
            raise AssertionError("EmployeeStore must not be consulted")

    monkeypatch.setattr(
        "src.ai.employee_store.EmployeeStore", _BoomStore
    )
    bot = _bot(env, model_id="pk:model-1")
    assert (
        chat_module._bot_model_for_session(f"workbench-{bot['id']}", ALICE)
        == "pk:model-1"
    )


# ---------------------------------------------------------------------- #
# HTTP 层：真实网关解析 Bot 模型并传进 get_assistant（= 实际调用的模型）。
# ---------------------------------------------------------------------- #


@pytest.fixture
def alice_headers():
    """alice（根账号）的人类令牌：Bot 行只认调用方可见范围，须本人调本人。"""
    from src.security import get_jwt_handler

    token, _payload = get_jwt_handler().create_token(
        subject=ALICE, metadata={"kind": "human", "scope": "L0"}
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def http_env(monkeypatch, tmp_path, store):
    chat_module._sessions.clear()
    chat_module._dedup_entries.clear()
    conv = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(
        "src.workbench.store.get_workbench_store", lambda: store
    )
    # E11（2026-12-10）：_bot_row_for_session 的跨账号回退已删除，Bot 行
    # 只认调用方可见范围（本人 + 其子树）。这里不伪造 identity manager——
    # 建应用时 main.py 需要真实 identity（account_root 等）；把 alice 登
    # 记为根账号、用 alice 令牌调自己的 Bot（旧写法靠回落读 Bot，修后该
    # 路径已不存在；跨账号被拒见 tests/test_e11_bot_row_isolation.py）。
    monkeypatch.setenv("JARVIS_ENV", "development")
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv(
        "JARVIS_HUMAN_IDENTITIES_FILE", str(tmp_path / "humans.json")
    )
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    identity_module.get_identity_manager().register_root_account(ALICE)
    captured = {}

    def _fake_get_assistant(session_id, principal, model_id=None, **kwargs):
        captured["model_id"] = model_id
        captured["session_id"] = session_id
        return JarvisAssistant(
            name=f"jarvis-{principal}-{session_id}",
            profile_principal=f"user-{principal}",
            audit_principal=principal,
            provider=_YieldingProvider(["ok"]),
        )

    monkeypatch.setattr(chat_module, "get_assistant", _fake_get_assistant)
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, store, captured
    chat_module._sessions.clear()
    chat_module._session_users.clear()
    chat_module._dedup_entries.clear()
    monkeypatch.setattr(identity_module, "_global_manager", None)


def test_http_stream_uses_bot_model_then_new_model(
    http_env, alice_headers, store
):
    """Bot 模型决定实际调用模型；换模型后下一条消息即用新模型。"""
    client, _, captured = http_env
    bot = _bot(store, model_id="pk:model-1")
    session_id = f"workbench-{bot['id']}"
    payload = {
        "message": "hi",
        "session_id": session_id,
        "use_knowledge": False,
    }
    with client.stream(
        "POST", "/v1/chat/stream", json=payload, headers=alice_headers
    ) as resp:
        assert resp.status_code == 200, resp.text
        list(resp.iter_lines())
    assert captured["model_id"] == "pk:model-1", captured
    assert captured["session_id"] == session_id

    # 换模型：下一条消息即用新模型（消息内容须不同，否则命中去重回放，
    # 根本不会走到 _assistant_for）。
    store.update_bot(["alice"], bot["id"], {"model_id": "pk:model-2"})
    with client.stream(
        "POST",
        "/v1/chat/stream",
        json={**payload, "message": "hi again"},
        headers=alice_headers,
    ) as resp:
        assert resp.status_code == 200, resp.text
        list(resp.iter_lines())
    assert captured["model_id"] == "pk:model-2", captured
