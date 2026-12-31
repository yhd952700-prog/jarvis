#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""openapi_contract_fuzz.py -- Schemathesis (MIT, dev-only) contract harness.

Whitehat suitable dev/CI item (2026-12-23 audit; integrated 2026-12-25).
Generates test cases from this repository's own OpenAPI contract
(``openapi.yaml``, the gateway snapshot verified by
``scripts/verify_openapi_contract.py``) and checks the contract structure
itself: every operation must parse, and sampled operations must yield a
generatable case.

Hard boundaries:
  * dev/CI only -- schemathesis is pinned in the pyproject ``dev`` extra,
    registered ``shipped: false`` in oss-registry.yaml, never imported by
    runtime code and never bundled in the formal package;
  * no network -- the schema is loaded from the local file and cases are
    only *generated* (dry run). ``Case.call`` is never invoked and no
    base URL is configured, so nothing here can hit an external target;
  * pointing this at a live instance is a separate, explicitly authorised
    step (own localhost/staging only), not done by this harness.

Usage: python scripts/openapi_contract_fuzz.py [--max-operations N]
Exit 1 if the contract has schema errors or no case could be generated.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA = ROOT / "openapi.yaml"


def dry_run(schema_path=DEFAULT_SCHEMA, max_operations=5, scan_limit=None):
    """Load the local contract and generate cases for sampled operations.

    Returns a summary dict; raises ImportError if schemathesis (dev extra)
    is not installed. Performs no network I/O.
    """
    from hypothesis import HealthCheck, find, settings
    from schemathesis import openapi

    schema = openapi.from_path(str(schema_path))
    operations = 0
    schema_errors = 0
    samples = []
    for result in schema.get_all_operations():
        try:
            operation = result.ok()
        except Exception:  # noqa: BLE001 - count, do not hide
            schema_errors += 1
            continue
        operations += 1
        if len(samples) < max_operations:
            case = find(
                operation.as_strategy(),
                lambda c: True,
                settings=settings(
                    max_examples=10,
                    deadline=None,
                    suppress_health_check=list(HealthCheck),
                ),
            )
            samples.append(
                {
                    "method": operation.method,
                    "path": operation.path,
                    "path_parameters": dict(case.path_parameters or {}),
                }
            )
        if scan_limit is not None and operations >= scan_limit:
            break
    return {
        "operations": operations,
        "schema_errors": schema_errors,
        "dry_cases": len(samples),
        "samples": samples,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--schema", default=str(DEFAULT_SCHEMA))
    parser.add_argument("--max-operations", type=int, default=5)
    args = parser.parse_args(argv)
    summary = dry_run(args.schema, max_operations=args.max_operations)
    for sample in summary["samples"]:
        print(f"dry-case {sample['method']} {sample['path']} {sample['path_parameters']}")
    print(
        "operations={operations} schema_errors={schema_errors} "
        "dry_cases={dry_cases}".format(**summary)
    )
    if summary["schema_errors"] or not summary["dry_cases"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
