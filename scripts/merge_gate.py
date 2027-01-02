#!/usr/bin/env python3
"""Merge gate: companion checks, missing one refuses merge.

Hughes 2026-12-30 16:44: all lines clear backlog / fix red;
companion hard gate in the machine merge mouth:
  1. collect: changed tests (and tests referencing a deleted
     src module) collect with zero errors;
  2. deps: ANY dependency manifest change (pyproject, npm, go,
     cargo, maven, composer, nuget, gradle, bundler, swift,
     Dockerfile/compose pins, packaging hashed requirements)
     carries its lockfile (where one exists in tree) + license
     registry + NOTICE + SBOM regen in the same diff -- the six
     companions (pin/lock/registry/NOTICE/SBOM/registry-table);
  3. delete: a deleted file under src/, scripts/,
     .github/workflows/ or frontend/src/ carries a tests/
     change in the same diff; a deleted src module also leaves
     no stale reference in tests/, src/, scripts/, docs/,
     skills/ or .github/;
  4. docs: a docs/README change passes
     scripts/check_docs_commands.py (real CLI parameters);
  5. claim: any markdown / claim-lint change passes
     scripts/lint_audit_claims.py --all (doc-audit HC-01 claim
     lint, ratchet baseline) BEFORE merge/push -- doc-audit
     #200-#210 went red in public CI because this lint only ran
     after push; CAS plumbing bypasses pre-commit, so the gate
     itself must run it.
Every verdict appends one JSON line to the tally file
(--tally PATH or $MERGE_GATE_TALLY) so blocked/allowed batches
are counted in public, never asserted from memory.
Usage: python scripts/merge_gate.py --base REF --head REF
       [--repo PATH] [--json] [--tally PATH]
       python scripts/merge_gate.py --staged [--repo PATH]
Callers (wired, not decoration): CI merge-gate job runs the
--base/--head form on every push/PR (ci-watch public path);
scripts/pre-commit-lint.sh runs --staged on every local commit.
CAS plumbing lines must run one of the two before update-ref.
Exit 0 = merge allowed; 1 = refused, reasons printed.
The repo working tree must be the head tree for collect/docs.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import time
import subprocess
import sys
from pathlib import Path

MANIFESTS = {"pyproject.toml", "requirements.txt"}
# Six companions for any manifest change (gatekeeper cluster69):
# pin + lock + license registry + NOTICE + SBOM + registry table.
COMPANIONS = ["uv.lock", "requirements.txt", "NOTICE.md",
              "docs/compliance/sbom-cyclonedx.json",
              "compliance/LICENSE-INVENTORY.json"]
REGISTRY_COMPANIONS = ["NOTICE.md",
                       "docs/compliance/sbom-cyclonedx.json",
                       "compliance/LICENSE-INVENTORY.json"]
MANIFEST_BASENAMES = {
    "pyproject.toml", "requirements.txt", "package.json", "go.mod",
    "Cargo.toml", "pom.xml", "composer.json", "build.gradle.kts",
    "build.gradle", "Package.swift", "Dockerfile",
}
LOCK_FOR = {"package.json": "package-lock.json", "go.mod": "go.sum",
            "Cargo.toml": "Cargo.lock", "composer.json": "composer.lock"}


def _is_manifest(path):
    base = path.rsplit("/", 1)[-1]
    if base in MANIFEST_BASENAMES:
        return True
    if base.endswith((".csproj", ".gemspec")):
        return True
    if re.fullmatch(r"(docker-)?compose[^/]*\.ya?ml", base):
        return True
    if path.startswith("packaging/") and base.endswith(
            "requirements.txt"):
        return True
    return False


def _pyproject_deps(repo, ref):
    """Dependency tables of pyproject at ref, or None."""
    import tomllib
    r = _git(repo, "show", f"{ref}:pyproject.toml")
    if r.returncode != 0:
        return None
    try:
        data = tomllib.loads(r.stdout)
    except Exception:
        return None
    project = data.get("project", {})
    return (project.get("dependencies"),
            project.get("optional-dependencies"),
            data.get("build-system", {}).get("requires"),
            data.get("tool", {}).get("uv", {}).get(
                "override-dependencies"))


def _required_companions(repo, changed, base=None, head=None):
    required = set()
    for path in changed:
        if not _is_manifest(path):
            continue
        if path == "pyproject.toml" and base:
            # Comment/marker/tool-config-only edits cannot
            # change the dependency set; companions regen
            # would be a zero diff, demanding changed files
            # forces fake edits (CI 53191591048 merge gate).
            before = _pyproject_deps(repo, base)
            after = _pyproject_deps(repo, head or "")
            if before is not None and before == after:
                continue
        if path.startswith("packaging/ci-") and path.endswith(
                "-poc-requirements.txt"):
            # Isolated Actions POC pins are not runtime deps:
            # SBOM/license inventory regen is a zero diff for
            # them; their registry companions are NOTICE +
            # oss-registry (CI 53211175750 merge gate).
            required.update(["NOTICE.md", "oss-registry.yaml"])
        else:
            required.update(REGISTRY_COMPANIONS)
        if path in MANIFESTS:
            required.update(COMPANIONS)
        lock = LOCK_FOR.get(path.rsplit("/", 1)[-1])
        if lock:
            lock_path = str(path.rsplit("/", 1)[0] + "/" + lock
                            if "/" in path else lock)
            # Only demand a lock that exists in tree (go-engine is
            # stdlib-only today: no go.sum to regen).
            if (repo / lock_path).exists():
                required.add(lock_path)
    return sorted(required)


def _run(argv, cwd, timeout):
    """Bounded child: timeout/spawn failure reads rc124/127, never raises.

    A hung git/pytest/lint child must refuse the merge with a reason,
    not crash the gate with a traceback (no verdict) or hang the job.
    """
    try:
        return subprocess.run(argv, cwd=cwd, capture_output=True,
                              text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or ""
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace")
        return subprocess.CompletedProcess(
            argv, 124, stdout=out,
            stderr=f"timed out after {timeout}s: {argv[0]}")
    except OSError as exc:
        return subprocess.CompletedProcess(
            argv, 127, stdout="", stderr=f"spawn failed: {exc}")


def _git(repo, *args):
    return _run(["git", "-C", str(repo), *args], None, 120)


def _parse_name_status(out):
    changed, deleted = [], []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status, path = parts[0], parts[-1]
        changed.append(path)
        if status.startswith("D"):
            deleted.append(path)
    return changed, deleted


def _diff(repo, base, head):
    r = _git(repo, "diff", "--name-status", f"{base}..{head}")
    if r.returncode != 0:
        # Fail closed: an unreadable diff is not an empty diff.
        return None, [f"git: diff {base}..{head} failed "
                      f"rc={r.returncode}: {(r.stderr or '').strip()}"]
    return _parse_name_status(r.stdout), None


def _module_names(deleted):
    names = []
    for path in deleted:
        if path.startswith("src/") and path.endswith(".py"):
            dotted = path[:-3].replace("/", ".")
            names.append((path, dotted))
            if dotted.endswith(".__init__"):
                names.append((path, dotted[:-9]))
    return names


def check_diff(repo, base, head):
    repo = Path(repo)
    parsed, error = _diff(repo, base, head)
    if error:
        return error
    changed, deleted = parsed
    return _check(repo, changed, deleted, head, base)


def check_staged(repo):
    """Same five checks on the staged (index) diff, pre-commit."""
    repo = Path(repo)
    r = _git(repo, "diff", "--cached", "--name-status")
    if r.returncode != 0:
        return [f"git: diff --cached failed rc={r.returncode}: "
                f"{(r.stderr or '').strip()}"]
    changed, deleted = _parse_name_status(r.stdout)
    return _check(repo, changed, deleted, None, "HEAD")


def _check(repo, changed, deleted, head, base=None):
    changed_set = set(changed)
    fails = []

    # 3. delete companion + stale references (also feeds collect)
    modules = _module_names(deleted)
    stale_tests = set()
    guarded_deletes = [p for p in deleted if p.startswith(
        ("src/", "scripts/", ".github/workflows/", "frontend/src/"))]
    if guarded_deletes and not any(
            p.startswith("tests/") for p in changed):
        fails.append(
            "delete: guarded file deleted without a tests/ "
            f"change in same diff: {sorted(guarded_deletes)}")
    if modules:
        for path, dotted in modules:
            for needle in (dotted, path):
                rev = [head] if head else []
                hit = _git(repo, "grep", "-l", "-F", needle, *rev,
                           "--", "tests", "src", "scripts", "docs", "skills",
                           ".github")
                if hit.returncode not in (0, 1):
                    # rc1 = no matches; anything else (incl. timeout
                    # rc124) must not read as "no stale references".
                    fails.append(
                        f"delete: git grep for {needle} failed "
                        f"rc={hit.returncode}: "
                        f"{(hit.stderr or '').strip()}")
                    continue
                for line in hit.stdout.splitlines():
                    ref = line.split(":", 1)[-1]
                    if ref not in deleted:
                        fails.append(
                            f"delete: stale reference to {needle} "
                            f"in {ref}")
                        if ref.startswith("tests/"):
                            stale_tests.add(ref)

    # 1. collect zero errors on changed + stale-referencing tests.
    # Helper modules under tests/ (e.g. _ubx005_fence_worker.py, a
    # subprocess worker; python_files=test_*.py) collect zero tests
    # and pytest exits 5, which failed CI 53246877687 merge gate on
    # a helper-only diff. Helpers still collect separately: rc5
    # (clean import, no tests) passes, any other rc (syntax/import
    # error, rc2) refuses -- the gate is not lowered. A test_*.py
    # collecting zero tests still refuses (rc5 not accepted there).
    changed_tests = {p for p in changed
                     if p.startswith("tests/") and p.endswith(".py")
                     and p not in deleted} | stale_tests
    targets = sorted(p for p in changed_tests
                     if p.rsplit("/", 1)[-1].startswith("test_"))
    helpers = sorted(changed_tests - set(targets))
    for group, ok_rc in ((targets, (0,)), (helpers, (0, 5))):
        if not group:
            continue
        r = _run([sys.executable, "-m", "pytest", "--collect-only",
                  "-q", *group], repo, 900)
        if r.returncode not in ok_rc:
            tail = (r.stdout + r.stderr).strip().splitlines()[-5:]
            fails.append("collect: pytest --collect-only failed "
                         f"on {group}: " + " | ".join(tail))

    # 2. dependency companions same diff (all ecosystems)
    required = _required_companions(repo, changed, base, head)
    if required:
        missing = [c for c in required if c not in changed_set]
        if missing:
            fails.append(
                "deps: dependency manifest changed without "
                f"same-diff companions: {missing}")

    # 4. docs commands real parameters
    if any(p == "README.md" or (p.startswith("docs/")
           and p.endswith(".md")) for p in changed):
        script = repo / "scripts" / "check_docs_commands.py"
        if script.exists():
            r = _run([sys.executable, str(script)], repo, 600)
            if r.returncode != 0:
                tail = (r.stdout + r.stderr).strip().splitlines()[-5:]
                fails.append("docs: check_docs_commands failed: "
                             + " | ".join(tail))

    # 5. claim lint hard gate (pre-push; doc-audit #200-#210 lesson)
    if any(p.lower().endswith(".md") for p in changed) or changed_set & {
            "scripts/lint_audit_claims.py",
            "scripts/audit_claim_baseline.txt"}:
        script = repo / "scripts" / "lint_audit_claims.py"
        if script.exists():
            r = _run([sys.executable, str(script), "--all"], repo, 600)
            if r.returncode != 0:
                tail = (r.stdout + r.stderr).strip().splitlines()[-8:]
                fails.append("claim: lint_audit_claims --all failed: "
                             + " | ".join(tail))
    return fails


def _tally(path, allowed, fails, base, head):
    """Append one verdict line; return (allowed, refused) counts."""
    counts = [0, 0]
    if path:
        try:
            for line in Path(path).read_text().splitlines():
                try:
                    counts[0 if json.loads(line)["allowed"] else 1] += 1
                except Exception:
                    continue
        except OSError:
            pass
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(
                    {"ts": int(time.time()), "allowed": allowed,
                     "fail_count": len(fails), "fails": fails,
                     "base": base, "head": head},
                    ensure_ascii=False) + "\n")
            counts[0 if allowed else 1] += 1
        except OSError:
            pass
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--staged", action="store_true",
                    help="check the staged diff (pre-commit caller)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--tally",
                    default=os.environ.get("MERGE_GATE_TALLY"),
                    help="append verdict JSONL here (blocked/allowed "
                         "tally, counted in public)")
    args = ap.parse_args(argv)
    if args.staged:
        fails = check_staged(args.repo)
    elif args.base:
        fails = check_diff(args.repo, args.base, args.head)
    else:
        ap.error("--base is required unless --staged")
    allowed_n, refused_n = _tally(
        args.tally, not fails, fails,
        "staged" if args.staged else args.base, args.head)
    if args.json:
        print(json.dumps(
            {"allowed": not fails, "fails": fails,
             "tally_allowed": allowed_n, "tally_refused": refused_n},
            ensure_ascii=False))
    elif fails:
        print("MERGE REFUSED:")
        for f in fails:
            print(" -", f)
    else:
        print("merge gate: all companion checks passed")
    if args.tally:
        print(f"merge gate tally: allowed={allowed_n} "
              f"refused={refused_n} (blocked batches counted, "
              "not asserted)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
