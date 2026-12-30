#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_openapi_contract.py — make the published API contract (openapi.yaml) VERIFIABLE.

WHY THIS EXISTS
---------------
`openapi.yaml` is the repository's only hand-maintained, machine-readable
description of the gateway's public HTTP surface. It was found (2026-10-04) to
describe an API that **does not exist**:

  * it declared 6 paths -- `/v1/health`, `/v1/metrics`, `/v1/ready`,
    `/v1/auth/token`, `/v1/api/providers`, `/v1/rbac/roles`
  * the running gateway (FastAPI, `src.gateway.main.get_app()`) exposes 58
  * **overlap was ZERO**: 6/6 declared paths were ghosts, 58/58 real paths
    were undeclared
  * it advertised a production host that the project does not operate

A reader (human or integrator or agent) trusting that file would have concluded
the gateway exposes a different API than it does. That is the worst class of doc
defect in this repo: not staleness, but *invention*.

WHAT THIS SCRIPT DOES
---------------------
It re-derives the contract from the running application and diffs it against the
committed file. Drift is a FAIL. It does NOT "fix" anything silently:

  * default        -> verify only, exit 1 on any drift (CI mode)
  * `--write`      -> regenerate openapi.yaml from the runtime (maintainer mode)

It deliberately does NOT load `.env` or require a server: the app object is
constructed in-process, which is exactly what makes this reproducible on a
laptop and on a CI runner.

HONESTY BOUNDARY
----------------
PASS means "the committed snapshot equals what the code currently produces".
It does NOT mean the endpoints work, are authenticated correctly, or are
production-ready -- several are known-open risks tracked elsewhere
(see MASTER_PROJECT_READINESS.md). This is a *contract-freshness* gate, not a
functional test. It also cannot see routes that exist in another ASGI app that
`src.gateway.main` does not mount; the diff is scoped to the mounted app.
"""

from __future__ import annotations

import argparse
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

CONTRACT_PATH = os.path.join(REPO_ROOT, "openapi.yaml")

from src.brand import BRAND_LOCKUP  # noqa: E402
from src.version import APP_VERSION  # noqa: E402

# Fields we intentionally do NOT diff, because they are maintainer-authored
# prose rather than machine-derived contract facts. Drift on `info.description`
# must never be able to break CI, otherwise nobody will re-generate.
IGNORED_TOP_LEVEL_KEYS = ("info", "servers", "tags", "externalDocs")

# Paths deliberately hidden from ``GET /openapi.json`` (``include_in_schema=False``)
# that are still part of the product's public HTTP surface and MUST stay
# documented. Each entry needs a reason. The exemption is only honoured when the
# route still exists in the mounted app's route table, so it can never hide a
# deleted endpoint.
SCHEMA_EXCLUDED_BUT_DOCUMENTED = {
    "/v1/startup": (
        "免鉴权只读启动探针（src/gateway/startup.py 用 include_in_schema=False 隐藏）；"
        "前端在登录前轮询它，所以不进 /openapi.json，但仍必须对外登记。"
    ),
}


def _load_runtime_spec_and_sources():
    # Use the shared helper instead of a bare ``get_app().openapi()``: it wraps
    # the app in a ``TestClient`` context manager (so the lifespan starts and
    # stops) and redirects ``AUDIT_DB_PATH`` to a throwaway db, so building the
    # spec never writes to -- or leaks -- the repository's frozen audit
    # evidence. See scripts/_gateway_app.py.
    from _gateway_app import gateway_openapi_spec_and_sources

    return gateway_openapi_spec_and_sources()


def _probe_whitelisted(path: str) -> int:
    """Hit a schema-excluded path for real; returns the HTTP status code."""
    from _gateway_app import gateway_probe_status

    return gateway_probe_status(path)


def _load_committed(path: str):
    """Bounded strict-YAML contract read (duplicate keys refused).

    A bare ``yaml.safe_load`` whole-read an unbounded file and let a
    duplicate ``paths:`` key silently replace the contract.
    """
    from pathlib import Path

    from src.common.yaml_value import parse_yaml_mapping, read_yaml_text_bounded

    spec_path = Path(path)
    if spec_path.is_symlink() or not spec_path.is_file():
        raise FileNotFoundError(path)
    text = read_yaml_text_bounded(spec_path, max_bytes=16 * 1024 * 1024)
    if text is None:
        raise ValueError("contract file unreadable or oversize")
    return parse_yaml_mapping(text, max_bytes=16 * 1024 * 1024)


def _judged_paths(spec):
    """Exact ``{normalised_path: entry}`` or ValueError.

    Garbage shapes used to crash the gate (entry int, paths list) or
    fake-pass it (spec list, garbage path key ignored, duplicate
    normalised paths hiding an extra operation).
    """
    if type(spec) is not dict:
        raise ValueError("invalid contract shape")
    paths = spec.get("paths")
    if paths is None:
        paths = {}
    if type(paths) is not dict or len(paths) > 8192:
        raise ValueError("invalid contract shape")
    out = {}
    for path, entry in paths.items():
        if type(path) is not str or not path or path != path.strip() \
                or len(path) > 2048:
            raise ValueError("invalid contract shape")
        if entry is None:
            entry = {}
        if type(entry) is not dict:
            raise ValueError("invalid contract shape")
        normalised = path.rstrip("/") if len(path) > 1 else path
        if normalised in out:
            raise ValueError("invalid contract shape")
        out[normalised] = entry
    return out


def _paths_of(spec):
    return set(_judged_paths(spec))


def _normalise(paths):
    """Strip a trailing slash so `/v1/x` and `/v1/x/` are one path."""
    out = set()
    for p in paths:
        if type(p) is not str:
            raise ValueError("invalid contract shape")
        out.add(p.rstrip("/") if len(p) > 1 else p)
    return out


_METHODS = {"get", "post", "put", "delete", "patch", "head",
            "options", "trace"}


def _operations(paths):
    """Map path -> set of HTTP methods, so a method-only change is still drift."""
    ops = {}
    for p, entry in paths.items():
        if type(entry) is not dict:
            raise ValueError("invalid contract shape")
        ops[p] = {
            m.upper()
            for m in entry
            if type(m) is str and m in _METHODS
        }
    return ops


def _canonical(obj) -> str:
    """Order-insensitive canonical form, so YAML/JSON key order is not drift."""
    import json

    try:
        return json.dumps(obj, sort_keys=True, ensure_ascii=False)
    except (TypeError, ValueError):
        raise ValueError("invalid contract shape") from None


def compare_contracts(runtime, committed, documented_excluded=()):
    """Pure drift comparison (unit-testable without building the gateway).

    Returns dict with ghosts / absent / method_drift / schema_drift /
    components_drift. ``documented_excluded`` paths (schema-hidden but
    documented, e.g. /v1/startup) are never ghosts and skip schema diff.
    Schema drift = same path+methods but parameters/responses changed:
    a route *change* without regenerating openapi.yaml must fail too,
    not only route additions/removals.
    """
    rt_raw = _judged_paths(runtime)
    cm_raw = _judged_paths(committed)
    runtime_paths = set(rt_raw)
    committed_paths = set(cm_raw)
    excluded = set(documented_excluded) & committed_paths

    ghosts = sorted((committed_paths - runtime_paths) - excluded)
    absent = sorted(runtime_paths - committed_paths)

    rt_ops = _operations(rt_raw)
    cm_ops = _operations(cm_raw)
    common = sorted(set(cm_ops) & set(rt_ops))
    method_drift = sorted(
        f"{p}: committed={sorted(cm_ops.get(p, set()))} runtime={sorted(rt_ops.get(p, set()))}"
        for p in common
        if cm_ops.get(p) != rt_ops.get(p)
    )
    schema_drift = sorted(
        p
        for p in common
        if p not in excluded and _canonical(cm_raw.get(p)) != _canonical(rt_raw.get(p))
    )
    components_drift = _canonical(committed.get("components")) != _canonical(
        runtime.get("components")
    )
    return {
        "ghosts": ghosts,
        "absent": absent,
        "method_drift": method_drift,
        "schema_drift": schema_drift,
        "components_drift": components_drift,
        "runtime_paths": runtime_paths,
        "committed_paths": committed_paths,
    }


def _route_origin(path, route_sources):
    """Look up the module:line that registered ``path`` (tolerant of a stray slash).

    A MISSING path must name its source file: otherwise the fix is a repo-wide
    grep and the same drift recurs. ``gateway_openapi_spec_and_sources()``
    derives this map from the mounted route table, so it is real provenance,
    not a guess.
    """
    for candidate in (path, path + "/", path.rstrip("/")):
        if candidate in route_sources:
            return route_sources[candidate]
    return []


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="regenerate openapi.yaml from the running gateway (maintainer mode)",
    )
    parser.add_argument("--contract", default=CONTRACT_PATH, help="path to the contract file")
    args = parser.parse_args(argv)

    try:
        runtime, route_sources = _load_runtime_spec_and_sources()
    except Exception as exc:  # fail loud: a silent skip would make this a fake gate
        print(f"FAIL: could not build the gateway app: {type(exc).__name__}: {exc}")
        print("      This gate cannot verify anything without the real app object.")
        return 2

    try:
        runtime_paths = _normalise(_paths_of(runtime))
    except ValueError:
        print("FAIL: runtime OpenAPI spec shape is invalid")
        return 2
    if not runtime_paths:
        print("FAIL: the running gateway exposed ZERO paths -- that is not a real contract.")
        return 2

    if args.write:
        import yaml

        committed = _load_committed(args.contract) or {}
        out = {
            "openapi": runtime.get("openapi", "3.1.0"),
            "info": {
                "title": f"{BRAND_LOCKUP} Gateway API",
                "version": APP_VERSION,
                "description": (
                    "GENERATED SNAPSHOT of the REAL runtime contract, exported from\n"
                    "`src.gateway.main.get_app().openapi()` by "
                    "`scripts/verify_openapi_contract.py --write`.\n\n"
                    "WHY THIS FILE USED TO BE WRONG: the previous hand-written openapi.yaml\n"
                    "declared 6 paths (`/v1/health`, `/v1/metrics`, `/v1/ready`,\n"
                    "`/v1/auth/token`, `/v1/api/providers`, `/v1/rbac/roles`) -- NOT ONE of\n"
                    "which exists in the running gateway (0/6 overlap), while omitting all 58\n"
                    "real paths. It also advertised a production host that the project\n"
                    "does not operate.\n\n"
                    "HONESTY RULES FOR THIS FILE:\n"
                    "* It is a SNAPSHOT, not the source of truth. The source of truth is the\n"
                    "  code: `GET /openapi.json` on a running gateway (the console reads that,\n"
                    "  not this file -- see `console-src/src/api.ts`).\n"
                    "* Verify freshness with `python scripts/verify_openapi_contract.py`.\n"
                    "  Drift is a FAIL, not a warning.\n"
                    "* Auth is fail-closed: most `/v1/*` paths require a human token.\n"
                    "  A path's presence here does NOT mean it is safe to call unauthenticated."
                ),
            },
            "servers": [
                {
                    "url": "http://localhost:8080",
                    "description": (
                        "Local gateway. Each path below carries its own prefix (e.g. `/v1/...`); "
                        "the server URL has no extra `/v1` suffix."
                    ),
                }
            ],
            "tags": committed.get("tags") or [],
            "paths": runtime.get("paths") or {},
        }
        # Carry over the documented-but-schema-excluded paths: regeneration must
        # not silently drop a real endpoint just because FastAPI hides it.
        for path in SCHEMA_EXCLUDED_BUT_DOCUMENTED:
            entry = (committed.get("paths") or {}).get(path)
            if entry:
                out["paths"][path] = entry

        if runtime.get("components"):
            out["components"] = runtime["components"]

        with open(args.contract, "w", encoding="utf-8") as fh:
            fh.write(
                "# AUTO-GENERATED from the running gateway by "
                "scripts/verify_openapi_contract.py --write.\n"
                "# DO NOT HAND-EDIT: hand edits are overwritten, and the next verify run\n"
                "# FAILS on drift.\n"
                "# Source of truth = GET /openapi.json on a live gateway.\n"
                "# Verify with: python scripts/verify_openapi_contract.py\n"
            )
            yaml.safe_dump(out, fh, sort_keys=True, allow_unicode=True, width=100)
        print(f"WROTE {os.path.relpath(args.contract, REPO_ROOT)} with {len(runtime_paths)} paths")
        return 0

    # ---- verify mode --------------------------------------------------
    try:
        committed = _load_committed(args.contract)
    except FileNotFoundError:
        print(f"FAIL: contract file not found: {args.contract}")
        return 1
    except Exception:
        print("FAIL: contract file is not a valid bounded YAML mapping")
        return 1

    if committed is None:
        print(f"FAIL: {os.path.relpath(args.contract, REPO_ROOT)} is empty -- a missing contract")
        print("      is not a contract. Run with --write.")
        return 1

    try:
        committed_paths = _normalise(_paths_of(committed))
    except ValueError:
        print("FAIL: contract shape is invalid (garbage paths/entries)")
        return 1

    documented_excluded = set(SCHEMA_EXCLUDED_BUT_DOCUMENTED) & committed_paths
    if documented_excluded:
        try:
            for path in sorted(documented_excluded):
                status = _probe_whitelisted(path)
                print(
                    f"NOTE: {path} is documented but excluded from /openapi.json "
                    f"by design -- {SCHEMA_EXCLUDED_BUT_DOCUMENTED[path]} "
                    f"(unauthenticated GET -> {status})"
                )
                if not 200 <= status < 300:
                    print(
                        f"FAIL: {path} is whitelisted as schema-excluded but a real "
                        f"unauthenticated GET returned {status}, not 2xx."
                    )
                    documented_excluded.discard(path)
        except Exception as exc:
            print(f"FAIL: could not probe the whitelisted paths: {type(exc).__name__}: {exc}")
            return 2

    try:
        drift = compare_contracts(runtime, committed, documented_excluded)
    except ValueError:
        print("FAIL: contract shape is invalid (garbage paths/entries)")
        return 1
    ghosts = drift["ghosts"]
    absent = drift["absent"]
    method_drift = drift["method_drift"]
    schema_drift = drift["schema_drift"]
    components_drift = drift["components_drift"]

    ok = True
    if ghosts:
        ok = False
        print(f"FAIL: {len(ghosts)} path(s) DECLARED IN THE CONTRACT DO NOT EXIST AT RUNTIME:")
        for p in ghosts:
            print(f"  - {p}")
        print("  A declared-but-absent endpoint is an invented capability: fix the contract")
        print("  (or the route), never soften this check.")
    if absent:
        ok = False
        print(f"FAIL: {len(absent)} runtime path(s) MISSING FROM THE CONTRACT:")
        for p in absent:
            origin = _route_origin(p, route_sources)
            where = ", ".join(origin) if origin else "来源模块未知（不在 app.routes 中可追溯）"
            print(f"  + {p}   <- {where}")
        print("  上面的 <- 就是新增该路由的源文件与行号；把对应条目补进契约，不要为过闸而删路由。")
    if method_drift:
        ok = False
        print(f"FAIL: {len(method_drift)} path(s) disagree on HTTP method:")
        for d in method_drift:
            print(f"  ~ {d}")
    if schema_drift:
        ok = False
        print(f"FAIL: {len(schema_drift)} path(s) changed schema (params/responses) "
              "without regenerating the contract:")
        for p in schema_drift:
            origin = _route_origin(p, route_sources)
            where = ", ".join(origin) if origin else "来源模块未知"
            print(f"  ~ {p}   <- {where}")
    if components_drift:
        ok = False
        print("FAIL: components (shared schemas) drifted from runtime.")

    for key in IGNORED_TOP_LEVEL_KEYS:
        if key in committed and key in runtime and committed[key] == runtime[key]:
            continue

    if ok:
        print(
            f"PASS: contract matches runtime -- {len(runtime_paths)} paths "
            f"(+{len(documented_excluded)} documented schema-excluded), "
            f"0 ghosts, 0 missing, methods and schemas agree."
        )
        print("      (freshness only: this does NOT assert the endpoints work)")
        return 0

    print(
        f"\nRESULT: FAIL ({len(ghosts)} ghost, {len(absent)} missing, "
        f"{len(method_drift)} method drift, {len(schema_drift)} schema drift, "
        f"components {'drifted' if components_drift else 'ok'})"
    )
    print("openapi.yaml is stale relative to the routes. Fix in the SAME batch:")
    print("  python scripts/verify_openapi_contract.py --write")
    print("then commit the regenerated openapi.yaml together with the route change.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
