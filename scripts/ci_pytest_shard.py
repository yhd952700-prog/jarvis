#!/usr/bin/env python3
"""CI test sharding: run one deterministic shard of the FULL pytest suite.

Why this exists (2026-12-18, public CI run 50256207369)
-------------------------------------------------------
The `test` job in .github/workflows/ci.yml ran the whole suite serially in
one job (`pytest tests/ -v`) under `timeout-minutes: 30`. The suite has
grown to ~14k tests; a local full run (80 batches / 3 workers) took
~70-80 min wall clock with a summed batch duration of 11133s (~185 min
serial-equivalent on a 1.5-CPU host). A single serial CI job cannot finish
inside 30 minutes, so GitHub cancelled it (result=cancelled), and every
downstream gate wired through `needs: test` + the CRITICAL-5 watchdog
(security, observability via security, guardrails, guardrails-extended,
lint, gate-check) then failed loudly by design. The watchdog was doing
its job; the root cause was a serial job with a timeout far below the
suite's real duration.

What this script does
---------------------
1. Collects the FULL suite (`pytest <target> --collect-only -q`) and
   parses the nodeids. The parsed count must equal pytest's own
   "N tests collected" summary, and nodeids must be unique -- otherwise
   the script exits 2 instead of silently sharding a partial list.
2. Sorts the nodeids. Sorting makes the partition a pure function of the
   collected set, identical on every runner regardless of collection
   order or plugin reordering. Sorted nodeids stay grouped by file, so a
   shard still runs mostly whole files (the same isolation model as the
   local 80-batch full regression), just in alphabetical order.
3. Assigns whole files to shards with a deterministic greedy balance
   (largest file first, each file to the currently smallest shard):
   shard i of N. The slices are disjoint and their union is exactly
   the full collected set -- no test is dropped, duplicated, or
   deselected. Shard counts therefore sum to the full collection
   count, which is printed on every run so coverage is auditable
   from the CI log alone.

   Why not the old contiguous alphabetical slice (ci48, CI run
   52556674611): the suite grew 14k -> 36753 tests and the heavy
   files cluster alphabetically (shard 10/12 held skills/soc/
   startup: 988 of 3062 tests in 37.5 min, cancelled at the 45 min
   timeout with 32% done; all 12 shards cancelled). Whole-file
   greedy assignment spreads heavy files across shards while
   keeping each file in one process (the isolation model the
   contiguous slice was protecting).
4. Runs pytest on exactly those nodeids (`-v --tb=short`, matching the
   previous serial invocation) and exits with pytest's exit code.

No test is skipped, deselected, or weakened by sharding: every collected
test runs in exactly one shard, in its own process on its own runner,
with the same services (redis/etcd) and locked dependencies as before.

Usage:
    python scripts/ci_pytest_shard.py --shard 3 --shards 32 tests/
    python scripts/ci_pytest_shard.py --shard 3 --shards 32 --collect-only tests/

Exit codes: pytest's exit code for the run; 2 for shard/collection
accounting errors (never a silent green); 128+signal when pytest was
killed by a signal (subprocess reports -N; returning it verbatim made
SIGTERM surface as opaque exit 241 with no FAILED line -- CI
53208301051 shard 31, orphan memory watchdog SIGTERMing pytest).
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

_COLLECTED_RE = re.compile(r"(\d+)(?:/\d+)?\s+tests?\s+collected")

# Timeout arithmetic, single authority (docs/testing/CI-TEST-ENVIRONMENT.md):
# collect cap 900s (15m) + shard run cap 3000s (50m) + setup/deps overhead
# budget 900s (15m) = 4800s = job timeout-minutes 80 in ci.yml / ci-cd.yml /
# release-readiness.yml shard jobs. Guarded by
# tests/test_ci_test_env_contract.py; change all four numbers together.
COLLECT_TIMEOUT_S = 900
SHARD_RUN_TIMEOUT_S = 3000
JOB_OVERHEAD_BUDGET_S = 900
JOB_TIMEOUT_MINUTES = 80
assert (COLLECT_TIMEOUT_S + SHARD_RUN_TIMEOUT_S + JOB_OVERHEAD_BUDGET_S
        == JOB_TIMEOUT_MINUTES * 60)


def collect_nodeids(target: str) -> list[str]:
    """Collect the full suite and return its sorted, unique nodeids.

    Fails loudly (SystemExit 2) if collection errors or if the parsed
    nodeid list does not reconcile with pytest's own collected count.
    """
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", target, "--collect-only", "-q",
             "-p", "no:cacheprovider"],
            cwd=str(REPO_ROOT), capture_output=True, text=True,
            timeout=COLLECT_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        # A wedged collection must produce a loud verdict, not a bare
        # traceback (cluster61: readiness legs call this before the
        # shard run cap even starts).
        print("::error::ci_pytest_shard: full collection timed out "
              "after 900s; refusing to shard a partial suite",
              file=sys.stderr)
        raise SystemExit(2) from None
    out = proc.stdout + proc.stderr
    if proc.returncode != 0:
        print(out[-8000:])
        print("::error::ci_pytest_shard: full collection failed "
              f"(pytest exit {proc.returncode}); refusing to shard a "
              "partial suite", file=sys.stderr)
        raise SystemExit(2)
    nodeids = [
        line.strip() for line in out.splitlines()
        if "::" in line and not line.startswith((" ", "\t"))
        and not line.startswith(("ERROR", "WARNING", "FAILED"))
    ]
    match = None
    for match in _COLLECTED_RE.finditer(out):
        pass
    if match is None:
        print(out[-8000:])
        print("::error::ci_pytest_shard: no 'N tests collected' summary "
              "found; cannot reconcile shard accounting", file=sys.stderr)
        raise SystemExit(2)
    reported = int(match.group(1))
    if len(nodeids) != reported:
        print(f"::error::ci_pytest_shard: parsed {len(nodeids)} nodeids but "
              f"pytest reported {reported} collected; refusing to shard "
              "an unreconciled list", file=sys.stderr)
        raise SystemExit(2)
    if len(set(nodeids)) != len(nodeids):
        print("::error::ci_pytest_shard: duplicate nodeids in collection; "
              "partition would not be disjoint", file=sys.stderr)
        raise SystemExit(2)
    return sorted(nodeids)


def shard_slice(nodeids: list[str], shard: int, shards: int) -> list[str]:
    """Whole-file greedy-balanced slice; slices partition the full list.

    Files (nodeid prefix before ``::``) are assigned largest-first to
    the currently smallest shard (ties: lowest shard index), a pure
    function of the collected set -- identical on every runner. The
    returned nodeids keep their sorted order within the shard.
    """
    if shards < 1:
        raise ValueError("shards must be >= 1")
    if not 0 <= shard < shards:
        raise ValueError(f"shard {shard} out of range for {shards} shards")
    files: dict[str, list[str]] = {}
    for nodeid in nodeids:
        files.setdefault(nodeid.split("::", 1)[0], []).append(nodeid)
    loads = [0] * shards
    owner: dict[str, int] = {}
    for name in sorted(files, key=lambda n: (-len(files[n]), n)):
        target = min(range(shards), key=lambda i: (loads[i], i))
        owner[name] = target
        loads[target] += len(files[name])
    return [n for n in nodeids
            if owner[n.split("::", 1)[0]] == shard]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shard", type=int, required=True,
                        help="0-based shard index")
    parser.add_argument("--shards", type=int, required=True,
                        help="total number of shards")
    parser.add_argument("--collect-only", action="store_true",
                        help="print shard accounting + nodeids, do not run")
    parser.add_argument("--coverage-data", metavar="PATH", default=None,
                        help="also measure coverage of src/ and write the "
                             "coverage.py data file to PATH (per-shard data "
                             "for a later `coverage combine` gate)")
    parser.add_argument("target", nargs="?", default="tests/",
                        help="pytest target to collect (default: tests/)")
    args = parser.parse_args(argv)

    nodeids = collect_nodeids(args.target)
    try:
        mine = shard_slice(nodeids, args.shard, args.shards)
    except ValueError as exc:
        print(f"::error::ci_pytest_shard: {exc}", file=sys.stderr)
        return 2
    print(f"ci_pytest_shard: shard {args.shard}/{args.shards} "
          f"runs {len(mine)} of {len(nodeids)} collected tests "
          f"(slices are disjoint; shard counts sum to {len(nodeids)})",
          flush=True)
    if args.collect_only:
        for nodeid in mine:
            print(nodeid)
        return 0
    if not mine:
        print("ci_pytest_shard: empty shard, nothing to run")
        return 0
    cmd = [sys.executable, "-m", "pytest", *mine, "-v", "--tb=short",
           "-p", "no:cacheprovider", "--durations=50"]
    env = None
    if args.coverage_data:
        # Per-shard coverage data; the combine gate owns the threshold.
        # COVERAGE_FILE is coverage.py's own data-file override.
        cmd += ["--cov=src"]
        env = {**os.environ, "COVERAGE_FILE": args.coverage_data}
    try:
        proc = subprocess.run(cmd, cwd=str(REPO_ROOT), timeout=SHARD_RUN_TIMEOUT_S,
                              env=env)
    except subprocess.TimeoutExpired:
        # A hung shard must produce a verdict, not burn the whole job
        # budget and die with no result (Release Readiness #13 shape).
        print(f"::error::ci_pytest_shard: shard timed out after {SHARD_RUN_TIMEOUT_S}s",
              file=sys.stderr)
        return 124
    if proc.returncode < 0:
        # pytest died by signal (OOM SIGKILL / watchdog SIGTERM / ...):
        # name it and use the shell 128+signal convention instead of
        # leaking -15 as exit 241 with zero FAILED lines to grep.
        import signal as _signal

        signum = -proc.returncode
        try:
            signame = _signal.Signals(signum).name
        except ValueError:
            signame = f"signal {signum}"
        print(f"::error::ci_pytest_shard: pytest killed by {signame} "
              f"({signum}); shard did not finish, last test in log "
              f"above is where it died", file=sys.stderr)
        return 128 + signum
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
