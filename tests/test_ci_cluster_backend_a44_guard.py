"""ci-backend-A44: three companion-drift faces from CI 52942131630.

1. oss-registry licence declarations drifted from dist-info reality
   (9 blocking items in verify_oss_licenses): wrong declared licence
   for aiohttp-retry/tree-sitter-pod/pycryptodome/neo4j, missing
   acknowledged for biopython/docutils, and dist-info prose spellings
   (sherpa-onnx/pypdfium2/shellingham) the judgement could not read.
2. oss queue guard still forbade nats-py after its true integration
   (2026-12-30 Hughes hot order, registry updated same batch).
3. testshards S5 listed six deleted test directories.
"""
from __future__ import annotations

import pathlib

import yaml

from src.common.license_value import (
    exact_text,
    judged_registry,
    lic_compatible,
    license_families,
    norm_name,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]

# dist-info licence text measured in CI 52942131630 (shard 20).
MEASURED = {
    "aiohttp-retry": "MIT License",
    "tree-sitter-pod": "MIT License",
    "pycryptodome": "BSD-2-Clause AND Unlicense AND MIT",
    "biopython": "LicenseRef-Biopython-License-Agreement",
    "sherpa-onnx": "Apache licensed, as found in the LICENSE file",
    "docutils": "Public Domain OR BSD License OR "
                "GNU General Public License (GPL)",
    "neo4j": "Apache-2.0 AND Python-2.0",
    "pypdfium2": "BSD-3-Clause, Apache-2.0, dependency licenses",
    "shellingham": "ISC License (ISCL)",
}


def test_registry_licences_match_measured_dist_info():
    reg = yaml.safe_load((ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8"))
    allow, restricted, registered = judged_registry(reg)
    for name, actual in MEASURED.items():
        comp = registered[norm_name(name)]
        declared = comp.get("license") or ""
        ack = exact_text(comp.get("acknowledged"), limit=4096) or ""
        families = license_families(actual)
        is_restricted = bool(families & restricted)
        is_allowed = bool(families) and families <= allow
        assert lic_compatible(declared, actual), (name, declared, actual)
        assert ack or not is_restricted, name
        assert ack or is_allowed or is_restricted, name


def test_prose_tail_does_not_mask_unknown_licence():
    assert lic_compatible("MIT", "MIT AND SomeCustom") is False
    assert lic_compatible("Apache-2.0", "MIT License") is False
    assert lic_compatible("MIT", "GPL-3.0") is False


def test_nats_py_integrated_not_forbidden():
    guard = (ROOT / "tests/test_oss_queue_recheck_c_20261225.py").read_text(
        encoding="utf-8")
    assert '"nats-py"' not in guard
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "- name: nats-py" in registry


def test_s5_shard_lists_only_existing_dirs():
    s5 = ROOT / "scripts/testshards/shards/S5.txt"
    for line in s5.read_text(encoding="utf-8").splitlines():
        rel = line.strip()
        if rel:
            assert (ROOT / rel).exists(), rel
