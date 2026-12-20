"""B-13 行为批：工作台聊天 Hub 未配置不回落旧 ai_model_configs 链。

负测先行：Hub 返回 None 时旧链 provider_for_task 绝不可被调用，
回复须诚实明示去「连接模型」；显式 pk:<model_pk> 须走 Hub 显式模型。
"""

from src.gateway import chat as chat_module
from src.model_hub import runtime


class _Assistant:
    def __init__(self, *args, **kwargs):
        self.provider = kwargs.get("provider")
        self.agent_id = ""

    def set_provider(self, provider):
        self.provider = provider


def _forbidden_legacy(*args, **kwargs):
    raise AssertionError("legacy ai_model_configs chain must not run")


def test_workbench_unconfigured_hub_does_not_fall_back(monkeypatch):
    monkeypatch.setattr(runtime, "provider_for_agent",
                        lambda agent_id, **kw: None)
    monkeypatch.setattr(chat_module, "provider_for_task", _forbidden_legacy)
    monkeypatch.setattr(chat_module, "JarvisAssistant", _Assistant)
    chat_module._sessions.clear()
    try:
        assistant = chat_module.get_assistant("workbench-bot-b13", "owner")
        reply = assistant.provider.generate("你好")
        assert "连接模型" in reply
    finally:
        chat_module._sessions.clear()


def test_workbench_explicit_pk_model_uses_hub(monkeypatch):
    sentinel = object()
    seen = {}

    def fake(agent_id, model_pk=None):
        seen["agent_id"] = agent_id
        seen["model_pk"] = model_pk
        return sentinel

    monkeypatch.setattr(runtime, "provider_for_agent", fake)
    monkeypatch.setattr(chat_module, "provider_for_task", _forbidden_legacy)
    monkeypatch.setattr(chat_module, "JarvisAssistant", _Assistant)
    chat_module._sessions.clear()
    try:
        assistant = chat_module.get_assistant(
            "workbench-bot-b13", "owner", model_id="pk:model-123")
        assert seen == {"agent_id": "bot-b13", "model_pk": "model-123"}
        assert assistant.provider is sentinel
    finally:
        chat_module._sessions.clear()
