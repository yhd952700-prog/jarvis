"""Face-3 alternative audit guard: Bifrost stays evaluated, not core.

Evidence (2026-12-31): maximhq/bifrost is Apache-2.0 (repo LICENSE
read at dev, GitHub API spdx Apache-2.0; enterprise features are a
separate commercial build, never taken). It is a Go gateway binary /
Docker image (v2.10.0 image ~125 MB), not a Python library: adopting
it means a second long-lived process holding provider keys in its
own config store, its own retries/fallbacks/virtual-keys/budgets/
request-logging and its own web UI -- a second routing/governance
authority unless src/ai/providers.py routing is deleted wholesale
and the Model Hub rewired to Bifrost's config API. Its provider
dialer (core/providers/utils ConfigureDialer/checkDialIP, read at
dev) does resolve-then-dial-IP-literal (DNS-pinning equivalent),
refuses RFC1918 by default (allow_private_network opt-in) and
always refuses link-local/unspecified -- but the POC proved a
302 to a loopback target IS followed (run 53112113926, landed
hit), loopback is
always allowed on any port, there is no trusted-vendor hostname
allowlist, no https-only-with-key rule, and configuring a proxy
skips the dial checks. That is narrower than src/ai/net_guard.py.
Whole-gateway behaviour is proven only by scripts/bifrost_guard_poc.py
on the CI runner (tools-verify, digest-pinned official image); the
terminal verdict lives in docs/OSS-FACE-REPLACEMENT-20261231.md
face 3. Until a migration deletes the self-built routing authority
in the same batch, Bifrost is not bundled, not a dependency, and
providers.py stays sole shipped routing authority.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIGEST = "sha256:b10c0e416b5f893f12e9349bd6468cb9e98fd9c2ca24fdeaa1799c6c117b47fc"


def test_bifrost_not_a_core_dependency():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "bifrost" not in pyproject.lower()
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "bifrost" not in requirements.lower()


def test_guarded_transport_stays_sole_routing_core():
    providers = (ROOT / "src/ai/providers.py").read_text(encoding="utf-8")
    assert "_guarded_transport_cls" in providers
    assert "follow_redirects=False" in providers
    assert "bifrost" not in providers.lower()


def test_poc_digest_pinned_and_wired_in_ci():
    poc = (ROOT / "scripts/bifrost_guard_poc.py").read_text(encoding="utf-8")
    assert "maximhq/bifrost:v2.10.0@" in poc
    assert DIGEST in poc
    assert "allow_private_network" in poc or "10.255.255.1" in poc
    workflow = (ROOT / ".github/workflows/tools-verify.yml").read_text(
        encoding="utf-8")
    assert "scripts/bifrost_guard_poc.py" in workflow
    assert "tests/test_bifrost_face3_audit.py" in workflow
