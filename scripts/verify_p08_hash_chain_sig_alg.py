#!/usr/bin/env python
"""P0-8b / P0-8c CI gate — hash-chain explicit algorithm + fail-closed verification.

Ground-truth proof (not prose) for the JARVIS hash-chain integrity containment:

  * The shared registry (src/common/hash_chain.py) dispatches on a *declared*
    algorithm name and is fail-closed: an unknown algorithm returns
    (False, "unknown") and is NEVER silently recomputed with a default.
  * Every on-disk JSON hash chain (HC-03/HC-04/HC-06; HC-02 legacy src.audit and HC-07 storage.backends deleted, kernels/audit is the sole authority; HC-05/HC-08 deleted 2026-12-19) now persists an explicit
    ``hash_alg`` envelope and verifies through that registry.
  * For EACH chain we perform a real round-trip against the filesystem with a
    freshly constructed store instance (independent disk read), then:
      - assert the persisted ``hash_alg`` is present and == "sha256";
      - assert verify_integrity() is True on reload;
      - tamper a record on disk and assert verify_integrity() becomes False;
      - flip the declared ``hash_alg`` to an unknown value and assert
        verify_integrity() is False (fail-closed — no fallback).

This script is the deployment / bundle-rebuild verification gate (P0-8c): a
non-zero exit blocks the bundle from being considered integrity-verified.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile

# Make the repo root importable when run directly from CI.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.common.hash_chain import (  # noqa: E402
    compute_hash,
    verify_declared_hash,
    DEFAULT_HASH_ALG,
)

# Chain implementations
from src.observability.store import ObservabilityStore  # noqa: E402
from src.observability.alerts.store import AlertStore  # noqa: E402
from src.plugins.sandbox.store import PluginSandboxStore  # noqa: E402

# Models needed to build valid records
from src.observability.models import Span  # noqa: E402
from src.observability.alerts.models import (  # noqa: E402
    Alert,
    AlertType,
    AlertSeverity,
)
from src.plugins.sandbox.models import SandboxExecutionContext  # noqa: E402


_RESULTS: list = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    _RESULTS.append((bool(ok), name, detail))
    status = "PASS" if ok else "FAIL"
    line = f"  [{status}] {name}"
    if detail:
        line += f"  -- {detail}"
    print(line)
    return bool(ok)


def _load_raw(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _dump_raw(path: str, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def test_shared_registry() -> None:
    print("\n== Shared registry (src/common/hash_chain.py) ==")
    digest = hashlib.sha256(b"jarvis").hexdigest()
    check(
        "compute_hash(sha256) == hashlib.sha256",
        compute_hash("sha256", b"jarvis") == digest,
    )
    ok, reason = verify_declared_hash("sha256", b"jarvis", digest)
    check("verify_declared_hash(sha256, correct) -> (True, 'ok')", ok and reason == "ok")
    ok, reason = verify_declared_hash("sha256", b"jarvis", "deadbeef")
    check("verify_declared_hash(sha256, wrong) -> (False, 'mismatch')", (not ok) and reason == "mismatch")
    # The core P0-8b property: unknown algorithm is fail-closed, never a fallback.
    ok, reason = verify_declared_hash("sha512-unknown", b"jarvis", digest)
    check(
        "verify_declared_hash(unknown) -> (False, 'unknown') [fail-closed]",
        (not ok) and reason == "unknown",
    )


# Per-chain configuration: how to build one valid record, where records live
# in the persisted JSON, and which field to flip for the tamper test.
CHAIN_CONFIGS = [
    {
        "hc": "HC-03",
        "cls": ObservabilityStore,
        "records_key": "spans",
        "tamper_field": "name",
        "factory": lambda s: s.emit_span(Span(span_id="s1", trace_id="t1", name="n1")),
    },
    {
        "hc": "HC-04",
        "cls": AlertStore,
        "records_key": "alerts",
        "tamper_field": "message",
        "factory": lambda s: s.emit_alert(
            Alert(
                id="a1",
                alert_type=AlertType.METRIC_THRESHOLD,
                name="n1",
                severity=AlertSeverity.LOW,
                message="m1",
                source="verify_p08",
            )
        ),
    },
    {
        "hc": "HC-06",
        "cls": PluginSandboxStore,
        "records_key": "contexts",
        "tamper_field": "plugin_id",
        "factory": lambda s: s.create_context(
            SandboxExecutionContext(plugin_id="p1", sandbox_id="s1")
        ),
    },
]


def main() -> int:
    print("P0-8b / P0-8c — hash-chain explicit algorithm + fail-closed verification")
    try:
        test_shared_registry()
    except Exception as exc:  # noqa: BLE001 - verdict, not traceback
        check("shared registry raised", False, f"{type(exc).__name__}: {exc}")

    for cfg in CHAIN_CONFIGS:
        try:
            hc = cfg["hc"]
            cls = cfg["cls"]
            records_key = cfg["records_key"]
            tamper_field = cfg["tamper_field"]
            print(f"\n== {hc} — {cls.__module__}.{cls.__name__} ==")

            tmp = tempfile.mkdtemp(prefix=f"p08_{hc}_")
            path = os.path.join(tmp, "store.json")

            # 1) Build a real store, write one record to disk.
            store = cls(storage_path=path)
            cfg["factory"](store)

            # 2) hash_alg must be persisted explicitly.
            raw = _load_raw(path)
            check(
                f"{hc}: hash_alg persisted and == '{DEFAULT_HASH_ALG}'",
                raw.get("hash_alg") == DEFAULT_HASH_ALG,
                f"got {raw.get('hash_alg')!r}",
            )

            # 3) Independent reload from disk → integrity must hold.
            reloaded = cls(storage_path=path)
            check(f"{hc}: verify_integrity() == True on reload", reloaded.verify_integrity() is True)

            # 4) Tamper a record on disk → integrity must detect it.
            recs = raw[records_key]
            first_key = next(iter(recs))
            recs[first_key][tamper_field] = "TAMPERED"
            _dump_raw(path, raw)
            tampered = cls(storage_path=path)
            check(
                f"{hc}: verify_integrity() == False after tamper",
                tampered.verify_integrity() is False,
            )

            # 5) Flip declared algorithm to an unknown value → fail-closed False.
            raw2 = _load_raw(path)
            raw2["hash_alg"] = "sha512-unknown"
            _dump_raw(path, raw2)
            unknown = cls(storage_path=path)
            check(
                f"{hc}: verify_integrity() == False on unknown hash_alg (fail-closed)",
                unknown.verify_integrity() is False,
            )

        except Exception as exc:  # noqa: BLE001
            # One chain crashing (e.g. HC-04 Alert.validate ValueError when
            # the TS warning-value core is unavailable under a wrong Node)
            # must record a FAIL for that chain and still emit the summary
            # verdict -- Release Readiness #13 died with a bare traceback
            # and no verdict. Root env cause is gated separately by the
            # workflow Node-version assert.
            check(f"{cfg['hc']}: chain raised before verdict", False,
                  f"{type(exc).__name__}: {exc}")

    total = len(_RESULTS)
    passed = sum(1 for ok, _, _ in _RESULTS if ok)
    failed = total - passed
    print("\n" + "=" * 64)
    print(f"P0-8b / P0-8c SUMMARY: {passed}/{total} checks passed, {failed} failed")
    print("=" * 64)
    # Written as two explicit returns rather than "return 0 if failed == 0 else 1":
    # tests/test_guardrail_scripts.py decides whether a gate can fail by AST, and
    # its helper only recognises a Return holding a literal non-zero int. The
    # conditional-expression form made our gate look toothless to that check.
    if failed:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
