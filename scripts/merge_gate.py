#!/usr/bin/env python3
"""Merge gate: five companion checks, missing one refuses merge.

Hughes 2026-12-30 16:44: all lines clear backlog / fix red;
companion hard gate in the machine merge mouth:
  1. collect: changed tests (and tests referencing a deleted
     src module) collect with zero errors;
  2. deps: a dependency manifest change carries uv.lock +
     requirements + NOTICE + SBOM regen in the same diff;
  3. delete: a deleted src module carries a tests/ change in
     the same diff and leaves no stale reference in tests/,
     src/ or .github/workflows/;
  4. docs: a docs/README change passes
     scripts/check_docs_commands.py (real CLI parameters);
  5. claim: any markdown / claim-lint change passes
     scripts/lint_audit_claims.py --all (doc-audit HC-01 claim
     lint, ratchet baseline) BEFORE merge/push -- doc-audit
     #200-#210 went red in public CI because this lint only ran
     after push; CAS plumbing bypasses pre-commit, so the gate
     itself must run it.
Usage: python scripts/merge_gate.py --base REF --head REF
       [--repo PATH] [--json]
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
import subprocess
import sys
from pathlib import Path

MANIFESTS = {"pyproject.toml", "requirements.txt"}
COMPANIONS = ["uv.lock", "requirements.txt", "NOTICE.md",
              "docs/compliance/sbom-cyclonedx.json"]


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
    return _check(repo, changed, deleted, head)


def check_staged(repo):
    """Same five checks on the staged (index) diff, pre-commit."""
    repo = Path(repo)
    r = _git(repo, "diff", "--cached", "--name-status")
    if r.returncode != 0:
        return [f"git: diff --cached failed rc={r.returncode}: "
                f"{(r.stderr or '').strip()}"]
    changed, deleted = _parse_name_status(r.stdout)
    return _check(repo, changed, deleted, None)


def _check(repo, changed, deleted, head):
    changed_set = set(changed)
    fails = []

    # 3. delete companion + stale references (also feeds collect)
    modules = _module_names(deleted)
    stale_tests = set()
    if modules:
        if not any(p.startswith("tests/") for p in changed):
            fails.append(
                "delete: src module deleted without a tests/ "
                f"change in same diff: {sorted(p for p, _ in modules)}")
        for path, dotted in modules:
            for needle in (dotted, path):
                rev = [head] if head else []
                hit = _git(repo, "grep", "-l", "-F", needle, *rev,
                           "--", "tests", "src", ".github")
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

    # 1. collect zero errors on changed + stale-referencing tests
    targets = sorted({p for p in changed
                      if p.startswith("tests/") and p.endswith(".py")
                      and p not in deleted} | stale_tests)
    if targets:
        r = _run([sys.executable, "-m", "pytest", "--collect-only",
                  "-q", *targets], repo, 900)
        if r.returncode != 0:
            tail = (r.stdout + r.stderr).strip().splitlines()[-5:]
            fails.append("collect: pytest --collect-only failed "
                         f"on {targets}: " + " | ".join(tail))

    # 2. dependency companions same diff
    if changed_set & MANIFESTS:
        missing = [c for c in COMPANIONS if c not in changed_set]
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--staged", action="store_true",
                    help="check the staged diff (pre-commit caller)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.staged:
        fails = check_staged(args.repo)
    elif args.base:
        fails = check_diff(args.repo, args.base, args.head)
    else:
        ap.error("--base is required unless --staged")
    if args.json:
        print(json.dumps({"allowed": not fails, "fails": fails},
                         ensure_ascii=False))
    elif fails:
        print("MERGE REFUSED:")
        for f in fails:
            print(" -", f)
    else:
        print("merge gate: all five checks passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
