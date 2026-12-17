"""R1 P2-3 regression: member with no Key gets the same chat guidance as root.

Before the fix, a root account with no model configured received a 200
guidance reply (MockProvider's not-configured message) while a member
account got a raw 409 ACCOUNT_KEY_NOT_CONFIGURED on the chat surface.
The fix falls back -- ONLY for that code and ONLY when no explicit
model_id was requested -- to the keyless guidance provider. Explicit
model_id denials (someone else's model) keep the 409, unchanged.
"""
import pytest

from src.ai.model_config import ModelConfigError
from src.ai.providers import MockProvider
from src.gateway import chat as chat_module


class _StubAssistant:
    def __init__(self, name=None, profile_principal=None, audit_principal=None, provider=None):
        self.provider = provider

    def set_provider(self, provider):
        self.provider = provider


def _raise_no_key(*args, **kwargs):
    raise ModelConfigError(
        409, "当前工作区暂未配置可用模型，请先添加自己的模型",
        code="ACCOUNT_KEY_NOT_CONFIGURED",
    )


@pytest.fixture()
def patched(monkeypatch):
    monkeypatch.setattr(chat_module, "provider_for_task", _raise_no_key)
    monkeypatch.setattr(chat_module, "JarvisAssistant", _StubAssistant)
    import src.gateway.a2a as a2a

    monkeypatch.setattr(a2a, "resolve_provider_with_fallback", _raise_no_key)
    chat_module._sessions.clear()
    chat_module._session_users.clear()
    chat_module._session_last_used.clear()
    yield
    chat_module._sessions.clear()
    chat_module._session_users.clear()
    chat_module._session_last_used.clear()


def test_member_without_key_gets_guidance_provider(patched):
    assistant = chat_module.get_assistant("s1", "member1", None, key_scope=None)
    assert isinstance(assistant.provider, MockProvider)
    # The guidance provider's reply is the human not-configured message.
    assert "还没有配置模型" in assistant.provider.generate("你好")


def test_explicit_model_id_still_raises_409(patched):
    with pytest.raises(ModelConfigError) as excinfo:
        chat_module.get_assistant("s2", "member1", "someone-elses-model", key_scope=None)
    assert excinfo.value.code == "ACCOUNT_KEY_NOT_CONFIGURED"
    assert excinfo.value.status_code == 409
