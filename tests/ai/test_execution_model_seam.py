"""执行侧模型凭据解析必须只有一个入口（账号体系接入前的接缝）。"""

from src.ai import llm_support, providers


class _FakeProvider:
    def __init__(self, reply: str = "ok") -> None:
        self.reply = reply
        self.prompts = []

    def generate_with_retry(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.reply


def test_execution_provider_resolves_through_the_single_seam(monkeypatch):
    sentinel = _FakeProvider()
    monkeypatch.setattr(providers, "resolve_provider", lambda: sentinel)

    assert llm_support.resolve_execution_provider("sub-account-a") is sentinel


class _Mock(providers.MockProvider):
    def __init__(self) -> None:
        super().__init__("mock", "mock-model")


def test_default_generate_goes_through_the_seam(monkeypatch):
    fake = _FakeProvider("连通成功")
    monkeypatch.setattr(llm_support, "resolve_execution_provider", lambda requester=None: fake)

    assert llm_support.default_generate("hi", requester="sub-account-a") == "连通成功"
    assert fake.prompts == ["hi"]


def test_default_generate_still_refuses_the_mock_provider(monkeypatch):
    monkeypatch.setattr(providers, "resolve_provider", lambda: _Mock())

    try:
        llm_support.default_generate("hi")
    except llm_support.ModelUnavailable as exc:
        # S3-5 naming sweep: the owner-visible refusal must not name the
        # internal MockProvider class; it says what happened in plain copy
        # and points at 连接模型 (59bcf78b4 copy). Structured failure:
        # not retryable, so the kernel stops instead of retrying a
        # configuration problem. The failure classifier must still
        # label this exact copy not_configured (marker parity).
        assert "还没有连接模型：没有可用的真实模型" in str(exc)
        assert "连接模型" in str(exc)
        assert "MockProvider" not in str(exc)
        assert exc.code == "model_unavailable"
        assert exc.retryable is False
        markers = dict(llm_support._MODEL_FAILURE_MARKERS)
        assert any(m in str(exc) for m in markers["not_configured"])
    else:  # pragma: no cover - would mean a fake answer was returned
        raise AssertionError("MockProvider must never produce a success")
