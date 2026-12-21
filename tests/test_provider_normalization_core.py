"""Provider normalization / resolver core (backend-five shard C).

Negative-first contract:
- unknown provider ids fail closed (never silently become ``mock``);
- a provider registered in one Space is invisible/unusable from another;
- credential material never appears in reprs, public dicts, or errors;
- unpriced models are never costed as 0.
"""

from __future__ import annotations

import pytest

from src.model_gateway.provider_normalization import (
    Pricing,
    ProviderNotAvailableError,
    ProviderRegistration,
    ProviderRegistryCore,
    UnknownProviderError,
    UnpricedModelError,
    estimate_cost,
    normalize_provider_id,
)


# --------------------------------------------------------------------------
# Normalization
# --------------------------------------------------------------------------

@pytest.mark.parametrize(
    "raw,expected",
    [
        ("openai", "openai"),
        (" OpenAI ", "openai"),
        ("open-ai", "openai"),
        ("anthropic", "anthropic"),
        ("Claude", "anthropic"),
        ("google", "google"),
        ("gemini", "google"),
        ("google_gemini", "google"),
        ("google-gemini", "google"),
        ("kimi", "moonshot"),
        ("moonshot", "moonshot"),
        ("deepseek", "deepseek"),
        ("ollama", "ollama"),
        ("self-host", "self_host"),
        ("selfhost", "self_host"),
        ("self_host", "self_host"),
        ("lm-studio", "lm_studio"),
        ("openai-compatible", "openai_compatible"),
        ("custom", "custom_endpoint"),
        ("openrouter", "openrouter"),
        ("mock", "mock"),
    ],
)
def test_normalize_known_aliases(raw, expected):
    assert normalize_provider_id(raw) == expected


@pytest.mark.parametrize("raw", ["", "   ", "nope-vendor", "gpt-4o", None, 42])
def test_normalize_unknown_fails_closed(raw):
    with pytest.raises(UnknownProviderError):
        normalize_provider_id(raw)


def test_unknown_never_becomes_mock():
    with pytest.raises(UnknownProviderError):
        normalize_provider_id("totally-unknown")


# --------------------------------------------------------------------------
# Space-scoped registry (Hermes scoped-registry core, JARVIS Space layer)
# --------------------------------------------------------------------------

def _reg(provider_id="deepseek", space_id="space-a", **kw):
    return ProviderRegistration(
        provider_id=provider_id,
        space_id=space_id,
        credential_ref=kw.pop("credential_ref", "vault://space-a/deepseek"),
        **kw,
    )


def test_space_registration_resolves_in_own_space_via_alias():
    core = ProviderRegistryCore()
    core.register(_reg())
    got = core.resolve("DeepSeek", space_id="space-a")
    assert got.provider_id == "deepseek"
    assert got.space_id == "space-a"


def test_cross_space_registration_is_not_usable():
    core = ProviderRegistryCore()
    core.register(_reg(space_id="space-a"))
    with pytest.raises(ProviderNotAvailableError):
        core.resolve("deepseek", space_id="space-b")
    assert core.get("deepseek", space_id="space-b") is None
    assert core.list_providers(space_id="space-b") == []


def test_global_registration_visible_everywhere_space_overrides():
    core = ProviderRegistryCore()
    core.register(_reg(space_id=None, credential_ref="vault://global/deepseek"))
    core.register(_reg(space_id="space-a"))
    assert core.resolve("deepseek", space_id="space-b").space_id is None
    assert core.resolve("deepseek", space_id="space-a").space_id == "space-a"
    # No-space view sees only the global registration, never a Space's.
    assert core.resolve("deepseek", space_id=None).space_id is None


def test_space_only_registration_invisible_without_space():
    core = ProviderRegistryCore()
    core.register(_reg(space_id="space-a"))
    with pytest.raises(ProviderNotAvailableError):
        core.resolve("deepseek", space_id=None)


def test_snapshot_restore_roundtrip():
    core = ProviderRegistryCore()
    first = _reg()
    core.register(first)
    snap = core.snapshot_registration("deepseek", space_id="space-a")
    assert snap is first
    second = _reg(credential_ref="vault://space-a/deepseek-2")
    core.register(second)
    assert core.restore_registration(
        "deepseek", second, first, space_id="space-a"
    )
    assert core.resolve("deepseek", space_id="space-a") is first
    # Stale restore (current no longer installed) is refused.
    assert not core.restore_registration(
        "deepseek", second, None, space_id="space-a"
    )


def test_register_rejects_unknown_provider_id():
    core = ProviderRegistryCore()
    with pytest.raises(UnknownProviderError):
        core.register(_reg(provider_id="nope-vendor"))


# --------------------------------------------------------------------------
# Credential non-leakage
# --------------------------------------------------------------------------

def test_credential_ref_never_in_repr_or_public_dict():
    reg = _reg(credential_ref="vault://space-a/secret-ref-123")
    assert "secret-ref-123" not in repr(reg)
    public = reg.public_dict()
    assert "secret-ref-123" not in str(public)
    assert public["has_credential"] is True
    assert public["provider_id"] == "deepseek"


def test_errors_do_not_leak_credential_ref():
    core = ProviderRegistryCore()
    core.register(_reg(credential_ref="vault://space-a/secret-ref-123"))
    with pytest.raises(ProviderNotAvailableError) as exc:
        core.resolve("deepseek", space_id="space-b")
    assert "secret-ref-123" not in str(exc.value)


# --------------------------------------------------------------------------
# Pricing: unpriced is never 0
# --------------------------------------------------------------------------

def test_unpriced_estimate_raises_not_zero():
    with pytest.raises(UnpricedModelError):
        estimate_cost(None, input_tokens=1000, output_tokens=1000)


def test_priced_estimate_math():
    pricing = Pricing(input_per_1k=0.001, output_per_1k=0.002)
    assert estimate_cost(pricing, input_tokens=1000, output_tokens=500) == pytest.approx(0.002)


def test_explicit_zero_pricing_is_allowed_and_distinct_from_unpriced():
    pricing = Pricing(input_per_1k=0.0, output_per_1k=0.0)
    assert estimate_cost(pricing, input_tokens=1000, output_tokens=1000) == 0.0


def test_negative_pricing_rejected():
    with pytest.raises(ValueError):
        Pricing(input_per_1k=-1.0, output_per_1k=0.0)


def test_registration_public_dict_unpriced_is_none_not_zero():
    assert _reg().public_dict()["pricing"] is None


# --------------------------------------------------------------------------
# Wired surfaces: src.providers registry + model_gateway cost optimizer
# --------------------------------------------------------------------------

def test_providers_registry_unknown_fails_closed_not_mock():
    from src.providers.registry import get_provider

    with pytest.raises(UnknownProviderError):
        get_provider("totally-unknown")


def test_providers_registry_aliases_still_resolve():
    from src.providers.registry import get_provider
    from src.providers.self_host import SelfHostProvider

    for alias in ("self_host", "self-host", "selfhost", " Self-Host "):
        assert isinstance(get_provider(alias), SelfHostProvider)


def test_cost_optimizer_unpriced_raises_not_zero():
    from src.model_gateway.cost_optimizer import CostOptimizer

    opt = CostOptimizer()
    assert opt.get_model_cost("unknown-model") is None
    with pytest.raises(UnpricedModelError):
        opt.calculate_cost("unknown-model", 1000, 1000)


def test_provider_adapter_normalizes_and_rejects_unknown():
    from src.model_gateway.provider_adapter import MockAdapter, ProviderAdapter

    adapter = MockAdapter()
    assert adapter.provider_type == "mock"

    class _Bad(ProviderAdapter):
        async def completion(self, messages, **kw):  # pragma: no cover
            return {}

        async def streaming_completion(self, messages, **kw):  # pragma: no cover
            yield {}

        def capabilities(self):  # pragma: no cover
            return self._capabilities

        def validate_request(self, request):  # pragma: no cover
            return True, ""

    with pytest.raises(UnknownProviderError):
        _Bad("nope-vendor", "some-model")
    ok = _Bad("Claude", "some-model")
    assert ok.provider_type == "anthropic"


# --------------------------------------------------------------------------
# End-to-end with a fake upstream (no real key, no external network)
# --------------------------------------------------------------------------

def test_e2e_space_resolve_then_fake_upstream_call():
    """Register in Space A -> resolve via alias -> call fake upstream.

    Space B must be refused before any network call is made.
    """
    import json
    import threading
    import urllib.request
    from http.server import BaseHTTPRequestHandler, HTTPServer

    seen = {}

    class _FakeUpstream(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802 - stdlib handler API
            length = int(self.headers.get("Content-Length") or 0)
            seen["body"] = json.loads(self.rfile.read(length) or b"{}")
            seen["auth_present"] = bool(self.headers.get("Authorization"))
            payload = json.dumps(
                {
                    "id": "chatcmpl-fake",
                    "choices": [
                        {"message": {"role": "assistant", "content": "pong"}}
                    ],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):  # keep test output clean
            pass

    server = HTTPServer(("127.0.0.1", 0), _FakeUpstream)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        core = ProviderRegistryCore()
        core.register(
            ProviderRegistration(
                provider_id="DeepSeek",
                space_id="space-a",
                credential_ref="vault://space-a/deepseek",
                model="deepseek-chat",
                base_url=f"http://127.0.0.1:{server.server_port}/v1",
                pricing=Pricing(input_per_1k=0.001, output_per_1k=0.002),
            )
        )
        # Cross-Space: refused at resolution, upstream never contacted.
        with pytest.raises(ProviderNotAvailableError):
            core.resolve("deepseek", space_id="space-b")
        assert seen == {}

        reg = core.resolve("deepseek", space_id="space-a")
        request = urllib.request.Request(
            f"{reg.base_url}/chat/completions",
            data=json.dumps(
                {
                    "model": reg.model,
                    "messages": [{"role": "user", "content": "ping"}],
                }
            ).encode(),
            headers={
                "Content-Type": "application/json",
                # Test-only bearer for the fake upstream; not a real key.
                "Authorization": "Bearer fake-upstream-test-token",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            body = json.loads(response.read())
        assert body["choices"][0]["message"]["content"] == "pong"
        assert seen["body"]["model"] == "deepseek-chat"
        cost = estimate_cost(
            reg.pricing,
            input_tokens=body["usage"]["prompt_tokens"],
            output_tokens=body["usage"]["completion_tokens"],
        )
        assert cost == pytest.approx(0.00002)
        # Public view for the frontend carries state, never the ref.
        public = reg.public_dict()
        assert public["has_credential"] is True
        assert "vault://" not in str(public)
    finally:
        server.shutdown()
        thread.join(timeout=5)
