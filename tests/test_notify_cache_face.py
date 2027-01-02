"""Notify/cache face guard: licence split + official pins.

SBOM winner batch 8: ntfy dual Apache-2.0/GPL-2.0 with the
Apache-2.0 path elected (no GPL taken), Valkey server
BSD-3-Clause winner over AGPLv3 Redis server (restricted,
never taken, not a fixture). valkey-py MIT is CI-only, not
shipped, so redis-py stays the one shipped RESP client.
This guard pins that adjudication and both entries.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ntfy_status_single_exit():
    from src.common.ntfy_status import IMAGE, ntfy_status

    assert IMAGE.startswith("binwiederhier/ntfy:v2.41.0@sha256:")
    status = ntfy_status()
    assert status["provider"] == "ntfy"
    assert status["licence"] == "Apache-2.0"
    assert status["pinned_version"] == "v2.41.0"
    assert status["bundled"] is False
    assert status["runs_ntfy"] is False
    src = (ROOT / "src/common/ntfy_status.py").read_text()
    assert "GPL-2.0" in src and "Apache-2.0" in src


def test_valkey_status_single_exit_not_shipped_client():
    from src.common.valkey_status import IMAGE, valkey_status

    assert IMAGE.startswith("valkey/valkey:9.2.2-alpine@sha256:")
    status = valkey_status()
    assert status["provider"] == "valkey"
    assert status["licence"] == "BSD-3-Clause"
    assert status["pinned_version"] == "9.2.2"
    assert status["bundled"] is False
    assert status["runs_valkey"] is False
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"valkey' not in pyproject  # CI-only, no duplicate organ
    assert '"redis>=5.0.0"' in pyproject  # shipped RESP client stays
    for path in (ROOT / "src").rglob("*.py"):
        if path.name == "valkey_status.py":
            continue
        text = path.read_text(errors="ignore")
        assert "\nimport valkey\n" not in text, path
        assert "from valkey import" not in text, path
        assert "from valkey." not in text, path


def test_entries_registry_notice_sbom_same_batch():
    api = (ROOT / "src/gateway/text_tools_api.py").read_text()
    assert '"ntfy-check"' in api
    assert '"valkey-check"' in api
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: ntfy" in registry
    assert "name: valkey" in registry
    assert "AGPLv3" in registry  # Redis server adjudication
    notice = (ROOT / "NOTICE.md").read_text()
    assert "ntfy (Apache-2.0" in notice
    assert "valkey (BSD-3-Clause" in notice
    sbom = (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text()
    # Neither server nor CI-only client is shipped: no purl.
    assert "pkg:pypi/valkey@" not in sbom
    assert "pkg:pypi/ntfy@" not in sbom


def test_poc_and_workflow_pinned_fixtures_only():
    poc = (ROOT / "scripts/notify_cache_poc.py").read_text()
    assert '"valkey": "6.2.0"' in poc
    assert "binwiederhier/ntfy:v2.41.0@sha256:" in poc
    assert "valkey/valkey:9.2.2-alpine@sha256:" in poc
    assert "AGPLv3" in poc and "never bundled" in poc
    assert ":latest" not in poc
    for op in ("v1/health", "poll=1", "Priority",
               "ping", "hset", "rpush", "pipeline",
               "pubsub", "publish", "eval", "delete"):
        assert op in poc, op
    assert "NOT_VERIFIED" in poc
    wf = (ROOT / ".github/workflows"
          / "notify-cache-verify.yml").read_text()
    assert "--require-hashes" in wf
    assert "packaging/ci-notify-cache-poc-requirements.txt" in wf
    req = (ROOT / "packaging"
           / "ci-notify-cache-poc-requirements.txt").read_text()
    assert "valkey==6.2.0" in req
    assert "--hash=sha256:" in req
    assert "main" in wf and "recovery/ci-root-cause" in wf
