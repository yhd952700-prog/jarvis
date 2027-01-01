"""Face-3 audit guard: LiteLLM stays a pinned preset, not core routing.

Evidence (2026-12-31): litellm 1.116.0 wheel is ~56 MB, core
requires cachetools<8 (Jarvis locks cachetools==8.0.5 as the TTL
authority) plus boto3/tokenizers/huggingface-hub, and its
completion() signature offers no httpx client/transport injection,
so adopting it as the routing core would bypass the guarded
transport (DNS pinning, no redirects, credential isolation) in
src/ai/providers.py. Self-built routing is retained with this
audit evidence; LiteLLM remains status-only via litellm-check.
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
