"""Face-3 audit guard: LiteLLM stays a pinned preset, not core routing.

Evidence (2026-12-31): litellm 1.116.0 wheel is ~58 MB, core
requires cachetools<8 (Jarvis locks cachetools==8.0.5 as the TTL
authority, so whole-package adoption forces a downgrade) plus
boto3/tokenizers/huggingface-hub. Injection points DO exist at
module level -- litellm.client_session (sync) and
litellm.aclient_session (async) httpx sessions; completion()
itself takes no transport argument. Whether every provider path
actually honours both injected sessions is proven only by the
dual-injection POC scripts/litellm_guard_poc.py on the CI runner
(tools-verify, litellm==1.116.0+cachetools==7.1.1 whole); the
per-provider terminal verdict lives in
docs/OSS-FACE-REPLACEMENT-20261231.md face 3. Until that verdict
shows all providers via the injected guard AND the cachetools
downgrade conflict is resolved, self-built routing in
src/ai/providers.py (guarded transport: DNS pinning, no
redirects, credential isolation) stays sole authority and
LiteLLM remains status-only via litellm-check.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_litellm_not_a_core_dependency():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for line in pyproject.splitlines():
        stripped = line.strip()
        assert not stripped.startswith('"litellm'), line
        assert not stripped.startswith("'litellm"), line
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "\nlitellm==" not in requirements


def test_guarded_transport_stays_sole_routing_core():
    providers = (ROOT / "src/ai/providers.py").read_text(encoding="utf-8")
    assert "_guarded_transport_cls" in providers
    assert "follow_redirects=False" in providers
    assert "assert_safe_runtime_target" in providers
    assert "import litellm" not in providers
    assert "from litellm" not in providers


def test_litellm_preset_status_only_enterprise_never_taken():
    from src.common.litellm_status import PINNED_VERSION, litellm_status

    assert PINNED_VERSION == "1.116.0"
    status = litellm_status()
    assert status["licence"] == "MIT"
    assert status["routes_models"] is False
    assert status["bundled"] is False
    assert "enterprise/ never taken" in status["note"]
    assert "sole shipped routing authority" in status["note"]
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "litellm/enterprise/ separately licensed, never" in notice


def test_poc_injects_both_sync_and_async_guard_sessions():
    poc = (ROOT / "scripts/litellm_guard_poc.py").read_text(encoding="utf-8")
    assert "litellm.client_session" in poc
    assert "litellm.aclient_session" in poc
    assert "MockTransport" in poc
    workflow = (ROOT / ".github/workflows/tools-verify.yml").read_text(encoding="utf-8")
    assert "scripts/litellm_guard_poc.py" in workflow
    assert "packaging/ci-litellm-poc-requirements.txt" in workflow
