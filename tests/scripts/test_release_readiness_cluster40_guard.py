"""Cluster40 guard: Release Readiness #13 root causes stay fixed.

#13 ran 1h39m with no verdict: serial full suite (~36753 tests)
under a 90-min cap, Node pin 24.24.0 vs runner v22.23.5 killing
the TS sidecar, and the hash-chain script dying on a bare
ValueError traceback (HC-04 Alert.validate when the warning-value
core is unavailable). Pins: both jobs setup-node 24.24.0 + early
version assert, 32-leg shard matrix wired to JARVIS_READINESS_SHARD,
p08 per-chain isolation so a summary verdict always prints.
"""
from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[2]
_WF = (_ROOT / ".github" / "workflows" /
       "release-readiness.yml").read_text(encoding="utf-8")
_P08 = (_ROOT / "scripts" /
        "verify_p08_hash_chain_sig_alg.py").read_text(encoding="utf-8")


def test_both_jobs_pin_and_assert_node() -> None:
    assert _WF.count("node-version: '24.24.0'") == 2
    assert _WF.count("Assert Node version") == 2
    assert _WF.count('"$v" != "v24.24.0"') == 2
    # assert sits after setup-node, before dependency install
    for m in re.finditer(r"Assert Node version", _WF):
        assert "Install Dependencies" in _WF[m.end():]


def test_readiness_shard_matrix_wired() -> None:
    assert "fail-fast: false" in _WF
    assert "JARVIS_READINESS_SHARD: ${{ matrix.shard }}/32" in _WF
    shards = re.search(r"shard: \[([0-9, \n]+)\]", _WF)
    assert shards, "matrix shard list missing"
    nums = [int(x) for x in shards.group(1).replace("\n", " ").split(",")
            if x.strip()]
    assert nums == list(range(32)), nums
    assert "--only C3,C12" in _WF


def test_p08_chain_isolation_emits_verdict() -> None:
    assert "chain raised before verdict" in _P08
    assert "SUMMARY" in _P08
    # isolation wraps the per-chain loop body, not just the summary
    loop = _P08.index("for cfg in CHAIN_CONFIGS:")
    assert "try:" in _P08[loop:loop + 200]
