"""Bot 卡上游模型名不得绕过 Model Hub 运行时桥。"""

from src.gateway import chat as chat_module
from src.model_hub import runtime


class _Assistant:
    def __init__(self, *args, **kwargs):
        self.provider = kwargs.get("provider")
        self.agent_id = ""

    def set_provider(self, provider):
        self.provider = provider


def test_workbench_upstream_model_id_uses_model_hub_bridge(monkeypatch):
    sentinel = object()
    seen = {}

    def fake_provider_for_agent(agent_id):
        seen["agent_id"] = agent_id
        return sentinel

    def forbidden_provider_for_task(*args, **kwargs):
        raise AssertionError("legacy provider chain must not run")

    monkeypatch.setattr(runtime, "provider_for_agent", fake_provider_for_agent)
    monkeypatch.setattr(chat_module, "provider_for_task", forbidden_provider_for_task)
    monkeypatch.setattr(chat_module, "JarvisAssistant", _Assistant)
    chat_module._sessions.clear()

    assistant = chat_module.get_assistant(
        "workbench-bot-deepseek", "owner", model_id="deepseek-flash"
    )

    assert seen["agent_id"] == "bot-deepseek"
    assert assistant.provider is sentinel
    chat_module._sessions.clear()
