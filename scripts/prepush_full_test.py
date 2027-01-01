#!/usr/bin/env python3
"""Pre-push full-test checklist (gatekeeper cluster69).

Hughes: local full test before pushing to GitHub; CI is final
verification only. Six steps, each a mature tool or an existing
repo gate -- this script is the checklist runner (configuration),
not a new test engine:

  collection  pytest --collect-only -q (zero collection errors)
  flake8      flake8 src (the Linting job surface)
  wf-refs     every scripts//packaging/ path referenced by a
              workflow exists in tree
  visual      scripts/frontend_gates.py self-test (visual gate
              cannot fake-green)
  compose     docker compose config when docker exists, else the
              static equivalent (pids single-authority + published
              ports loopback) labelled as equivalent, never as the
              real thing
  claim       scripts/lint_audit_claims.py --all
  deps        uv lock --check (resolves every extra; a face whose
              pins conflict with the core -- invokeai numpy,
              presidio numpy, llamafactory av -- fails here,
              before push, not in CI Lockfile Freshness)
  sbom        scripts/generate_sbom.py --check (committed SBOM
              byte-identical to a fresh generation; dependency
              changes must regen SBOM in the same batch)

Usage: python scripts/prepush_full_test.py [--repo PATH]
       [--only STEP] [--list]
Exit 0 = every selected step passed; 1 = refused, steps named.
"""
from __future__ import annotations

import argparse
import re
import shutil
import os
import subprocess
import sys
import time
from pathlib import Path

STEPS = ["collection", "flake8", "wf-refs", "visual", "compose",
         "claim", "deps", "sbom"]


def _run(argv, cwd, timeout):
    try:
        return subprocess.run(argv, cwd=cwd, capture_output=True,
                              text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(argv, 124, "", "timeout")
    except OSError as exc:
        return subprocess.CompletedProcess(argv, 127, "", str(exc))


def _tail(proc, n=5):
    return " | ".join(
        (proc.stdout + proc.stderr).strip().splitlines()[-n:])


def step_collection(repo):
    # True full collection, streamed to a file under repo/.tmp --
    # never capture_output: ~39k nodeids in RAM plus pytest's own
    # collection footprint OOM-killed a local run (rc=137, 2m50s,
    # 2026-12-31) and a tail-only detail hid count/timing. Prefer
    # the repo .venv (locked [tests]+[migrations] env CI uses);
    # fall back to the invoking interpreter, labelled.
    venv_py = repo / ".venv" / "bin" / "python"
    exe = str(venv_py) if venv_py.exists() else sys.executable
    tmp = repo / ".tmp"
    tmp.mkdir(exist_ok=True)
    log = tmp / "prepush-collect.log"
    env = {**os.environ, "TMPDIR": str(tmp)}
    start = time.monotonic()
    try:
        with open(log, "wb") as fh:
            r = subprocess.run(
                [exe, "-m", "pytest", "tests/", "--collect-only",
                 "-q", "-p", "no:cacheprovider"],
                cwd=repo, stdout=fh, stderr=subprocess.STDOUT,
                timeout=1800, env=env)
        rc = r.returncode
    except subprocess.TimeoutExpired:
        rc = 124
    except OSError as exc:
        return False, f"collection could not start: {exc}"
    secs = round(time.monotonic() - start, 1)
    text = log.read_text(errors="replace")
    m = re.search(r"(\d+) tests? collected", text)
    collected = int(m.group(1)) if m else 0
    errors = len(re.findall(r"^ERROR ", text, re.M))
    detail = (f"collected={collected} errors={errors} rc={rc} "
              f"secs={secs} exe={exe} log={log}")
    if rc == 124:
        detail += " (collection timed out at 1800s; wedged, not slow-pass)"
    elif rc == 137:
        detail += " (OOM-killed during collection; free memory / use repo .venv, do not shrink scope)"
    ok = rc == 0 and collected > 0 and errors == 0
    return ok, detail


def step_flake8(repo):
    exe = shutil.which("flake8")
    argv = [exe, "src"] if exe else [
        sys.executable, "-m", "flake8", "src"]
    r = _run(argv, repo, 900)
    return r.returncode == 0, _tail(r)


def step_wf_refs(repo):
    wf = repo / ".github" / "workflows"
    missing = []
    for path in sorted(wf.glob("*.yml")):
        for ref in re.findall(
                r"(?:scripts|packaging)/[\w./-]+\.(?:py|ps1|sh)",
                path.read_text()):
            if not (repo / ref).exists():
                missing.append(f"{path.name}:{ref}")
    return not missing, "; ".join(missing) or "all refs exist"


def step_visual(repo):
    script = repo / "scripts" / "frontend_gates.py"
    if not script.exists():
        return False, "frontend_gates.py missing"
    r = _run([sys.executable, str(script), "self-test"], repo, 900)
    return r.returncode == 0, _tail(r)


def step_compose(repo):
    files = sorted(repo.glob("docker-compose*.yml")) + sorted(
        (repo / "infra").glob("*/docker-compose.yml"))
    if not files:
        return False, "no compose files found"
    # Static pids single-authority ban runs in EVERY environment:
    # compose-go accepts a lone legacy pids_limit, so docker-present
    # hosts (CI) previously skipped the ban entirely and the
    # gatekeeper guard passed locally / failed in CI. Docker config
    # below is an additional check, never a substitute.
    problems = []
    for path in files:
        text = path.read_text()
        # Single authority: deploy.resources.limits.pids only. The
        # legacy pids_limit form is banned outright (not only beside
        # limits): main still carries the double-write form and
        # Deployed #106/#107 recurred because the old check needed
        # both spellings in one file to fire.
        if re.search(r"^\s+pids_limit:", text, re.M):
            problems.append(f"{path.name}: legacy pids_limit "
                            "(use deploy limits pids)")
        try:
            import yaml
            services = (yaml.safe_load(text) or {}).get(
                "services") or {}
        except Exception:
            services = {}
        for name, svc in services.items():
            if not isinstance(svc, dict):
                continue
            limits = ((svc.get("deploy") or {}).get(
                "resources") or {}).get("limits") or {}
            if limits and "pids" not in limits:
                problems.append(
                    f"{path.name}:{name} limits without pids")
    if problems:
        return False, "; ".join(problems)
    if shutil.which("docker"):
        for path in files:
            r = _run(["docker", "compose", "-f", str(path),
                      "config", "-q"], repo, 300)
            if r.returncode != 0:
                return False, f"{path.name}: {_tail(r)}"
        return True, (f"pids static ban ok + docker compose "
                      f"config ok x{len(files)}")
    return (True,
            f"static equivalent ok x{len(files)} "
            "(no docker on this host; real config owed in CI)")


def step_claim(repo):
    script = repo / "scripts" / "lint_audit_claims.py"
    if not script.exists():
        return False, "lint_audit_claims.py missing"
    r = _run([sys.executable, str(script), "--all"], repo, 900)
    return r.returncode == 0, _tail(r)


def step_deps(repo):
    # Dependency-conflict precheck: uv resolves the whole lock
    # (core + every extra) before push. A new face pin that
    # conflicts with the core fails here in seconds instead of
    # reddening CI Lockfile Freshness after push (invokeai /
    # presidio numpy, 2027-01-01). Fail closed when uv is absent:
    # an unrun check is not a pass.
    exe = shutil.which("uv") or str(
        Path.home() / ".local" / "bin" / "uv")
    if not Path(exe).exists():
        return False, "uv not found; dependency check NOT run"
    r = _run([exe, "lock", "--check"], repo, 600)
    return r.returncode == 0, _tail(r) or "uv lock --check ok"


def step_sbom(repo):
    # SBOM companion in the same batch: committed SBOM must be
    # byte-identical to a fresh generation. Needs cyclonedx-bom
    # in the invoking interpreter (tools venv / CI); fail closed
    # with the reason instead of silently skipping.
    script = repo / "scripts" / "generate_sbom.py"
    if not script.exists():
        return False, "generate_sbom.py missing"
    r = _run([sys.executable, str(script), "--check"], repo, 900)
    if r.returncode != 0 and "cyclonedx" in (
            r.stdout + r.stderr).lower() and (
            "No module" in r.stderr or "not found" in r.stderr):
        return False, ("cyclonedx-bom absent in this interpreter; "
                       "SBOM check NOT run (use tools venv / CI)")
    return r.returncode == 0, _tail(r)


RUNNERS = {
    "collection": step_collection,
    "flake8": step_flake8,
    "wf-refs": step_wf_refs,
    "visual": step_visual,
    "compose": step_compose,
    "claim": step_claim,
    "deps": step_deps,
    "sbom": step_sbom,
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--only", choices=STEPS)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args(argv)
    if args.list:
        for step in STEPS:
            print(step)
        return 0
    repo = Path(args.repo)
    selected = [args.only] if args.only else STEPS
    failed = []
    for step in selected:
        ok, detail = RUNNERS[step](repo)
        print(f"[{'PASS' if ok else 'FAIL'}] {step}: {detail}")
        if not ok:
            failed.append(step)
    print(f"prepush full test: {len(selected) - len(failed)}/"
          f"{len(selected)} passed"
          + (f"; refused steps: {failed}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
