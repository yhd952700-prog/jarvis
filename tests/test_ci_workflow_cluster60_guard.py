"""workflow cluster60 guard: setup-go cache census.

actions/setup-go enables its module/build cache by default; omitting
the `cache` input leaves it on. The zizmor cache-poisoning round
disabled it on the publishing surfaces (ci-cd, windows-installer) and
registered a reasoned retention for ci.yml / dual-engine-contract.yml
(neither publishes a release; Go module downloads are integrity
checked against go.sum). Three later setup-go steps were never
registered either way: codeql.yml's Go leg (uploads SARIF to code
scanning) and supply-chain-audit.yml's govulncheck + go-sdk-check
jobs (the audit binary / SDK build would be built from the cache).
All three now set `cache: false`.

This guard censuses every setup-go step in every workflow: each one
must either set `cache: false` or be one of the two registered
retention sites. A new setup-go step with the cache left on -- or a
retention site multiplying -- goes red here instead of silently
joining the unregistered set.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github/workflows"

# Registered retention (test_zizmor_cache_poisoning_guard.py): exactly
# one cache-enabled setup-go in each of these two workflows.
RETENTION = {"ci.yml": 1, "dual-engine-contract.yml": 1}


def _setup_go_blocks(text):
    """Yield the with-block text following each setup-go uses."""
    for m in re.finditer(r"uses:\s*actions/setup-go@\S+[^\n]*\n", text):
        rest = text[m.end():]
        nxt = re.search(r"\n\s*- (name|uses):", rest)
        yield rest[:nxt.start()] if nxt else rest


def test_setup_go_cache_census():
    workflows = sorted(WF.glob("*.yml"))
    assert len(workflows) >= 18, "workflow census shrank"
    total = 0
    for wf in workflows:
        blocks = list(_setup_go_blocks(wf.read_text()))
        total += len(blocks)
        cache_on = [b for b in blocks if "cache: false" not in b]
        allowed = RETENTION.get(wf.name, 0)
        assert len(cache_on) == allowed, (
            f"{wf.name}: {len(cache_on)} cache-enabled setup-go "
            f"step(s), registered retention is {allowed}"
        )
    assert total >= 7, "setup-go census shrank"


def test_audit_and_codeql_setup_go_cache_off():
    for name in ("codeql.yml", "supply-chain-audit.yml"):
        blocks = list(_setup_go_blocks((WF / name).read_text()))
        assert blocks, f"{name}: no setup-go step found"
        for block in blocks:
            assert "cache: false" in block, f"{name}: setup-go cache on"
