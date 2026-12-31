"""SkillSpector (Apache-2.0) dev-only skill security scan gate.

Chosen 2026-12-25 over Cisco skill-scanner (see
docs/OSS-QUEUE-B-20261225.md, C slice): pure-Python wheel, Python
>=3.12 matching this repo, static pattern checks with optional LLM
analysis. Cisco's package pulls litellm (a second model-routing
authority), a fastapi/uvicorn server surface and a compiled
manylinux wheel, so it was registered as the rejected alternative.

Rules enforced here, before any scanner process starts:
- pinned version only (pyproject dev extra); a different installed
  version is refused, never silently used;
- local paths only: URL / git-remote targets are refused, the gate
  never fetches a skill pack from the network;
- LLM analysis stays off unless the operator passes explicit
  scanner arguments after ``--``; provider API keys are stripped
  from the child environment by default so a static scan cannot
  spend model quota or leak keys into a scanner subprocess;
- not runtime, not shipped (oss-registry shipped=false).

The scanner itself is an external dev tool. This module imports
nothing from it, so it is importable and unit-testable without the
dev extra installed. Baseline run over skills/ is recorded in
docs/OSS-QUEUE-B-20261225.md. Per-skill A/B suppressions live in
scripts/skillspector-baselines/<name>.yaml (recursive scans do not
accept --baseline; scan each sub-skill with its own baseline), each
entry carrying its class, reason and expiry. Design-accepted C
findings are suppressed the same way (2026-12-26 remaining-18
batch); fingerprints bind the whole component file, so any edit
to a listed file requires review and baseline regeneration. The
gate remains non-blocking in CI until the per-skill baseline sweep
(``--sweep``, wired 2026-12-26) has run green there; the sweep
itself exits non-zero on any active finding or unsuppressed
HIGH/CRITICAL, so flipping the CI job to blocking is a deliberate
one-line batch, never silent.
"""
from __future__ import annotations

import importlib.metadata
import json
import os
import re
import tempfile
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

PINNED_VERSION = "2.14.0"
PACKAGE = "skillspector"
EXECUTABLE = "skillspector"

# Provider keys never handed to the scanner subprocess by default.
_STRIPPED_ENV = (
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "LANGSMITH_API_KEY",
    "LANGCHAIN_API_KEY",
)


def installed_version() -> str | None:
    try:
        return importlib.metadata.version(PACKAGE)
    except importlib.metadata.PackageNotFoundError:
        return None


def inventory_skills(root: Path) -> list[str]:
    """Skill directory names under <root>/skills (sorted, dirs only)."""
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(p.name for p in skills_dir.iterdir() if p.is_dir())


def check_target(target: str) -> Path:
    """Local existing path only; refuse anything network-shaped."""
    lowered = target.lower()
    if "://" in lowered or lowered.startswith(("git@", "git:")):
        raise ValueError(f"remote skill target refused: {target!r}")
    path = Path(target)
    if not path.exists():
        raise ValueError(f"skill target does not exist: {target!r}")
    return path


def child_env(base: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if base is None else base)
    for key in _STRIPPED_ENV:
        env.pop(key, None)
    return env


def preflight(root: Path) -> dict:
    version = installed_version()
    return {
        "package": PACKAGE,
        "pinned_version": PINNED_VERSION,
        "installed_version": version,
        "pin_ok": version == PINNED_VERSION,
        "executable": shutil.which(EXECUTABLE),
        "skills_count": len(inventory_skills(root)),
    }


def build_command(target: Path, scanner_args: list[str]) -> list[str]:
    # Operator-supplied scanner arguments are forwarded verbatim
    # after the local target; this gate invents no scanner flags.
    return [EXECUTABLE, str(target), *scanner_args]


BASELINES_DIR = "scripts/skillspector-baselines"
_HIGH_SEVERITIES = {"HIGH", "CRITICAL"}


def baseline_path(root: Path, skill: str) -> Path | None:
    path = root / BASELINES_DIR / f"{skill}.yaml"
    return path if path.is_file() else None


def expired_baseline_entries(path: Path, today: date) -> list[str]:
    """Expiry dates in baseline reasons that are not after today."""
    text = path.read_text(encoding="utf-8")
    return [
        d for d in re.findall(r"expires (\d{4}-\d{2}-\d{2})", text)
        if date.fromisoformat(d) <= today
    ]


def sweep_command(root: Path, skill: str, output: Path) -> list[str]:
    cmd = [
        EXECUTABLE, str(root / "skills" / skill),
        "--no-llm", "--format", "json", "--output", str(output),
    ]
    baseline = baseline_path(root, skill)
    if baseline is not None:
        cmd += ["--baseline", str(baseline)]
    return cmd


def _run_scanner(cmd: list[str], output: Path) -> dict:
    proc = subprocess.run(cmd, env=child_env(), check=False,
                          capture_output=True, text=True, timeout=900)
    # Scanner exits 1 when findings exist; the JSON report is the
    # authority, not the exit code. Missing/unparseable report is
    # an error, never a pass.
    try:
        return json.loads(output.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(
            f"scanner produced no parseable report (rc={proc.returncode}): "
            f"{proc.stderr.strip()[-500:]}"
        ) from exc


def sweep(root: Path, runner=None, today: date | None = None) -> tuple[int, dict]:
    """Per-skill baseline sweep over skills/.

    Fails (rc 1) when any skill has active findings, any
    unsuppressed HIGH/CRITICAL, an expired baseline entry, or a
    scanner error. New skills are swept automatically (inventory
    is directory-driven), so a new skill with findings cannot slip
    through unnoticed once the CI job is blocking.
    """
    runner = runner or _run_scanner
    today = today or date.today()
    skills = inventory_skills(root)
    results, failures = [], []
    with tempfile.TemporaryDirectory(prefix="skillspector-sweep-") as tmp:
        for skill in skills:
            baseline = baseline_path(root, skill)
            expired = (
                expired_baseline_entries(baseline, today) if baseline else []
            )
            output = Path(tmp) / f"{skill}.json"
            try:
                report = runner(sweep_command(root, skill, output), output)
            except RuntimeError as exc:
                results.append({"skill": skill, "error": str(exc)})
                failures.append(skill)
                continue
            issues = report.get("issues") or []
            high = sum(
                1 for i in issues
                if str(i.get("severity", "")).upper() in _HIGH_SEVERITIES
            )
            row = {
                "skill": skill,
                "active": len(issues),
                "high": high,
                "suppressed": report.get("suppressed_count", 0),
                "expired_baseline": expired,
            }
            results.append(row)
            if row["active"] or high or expired:
                failures.append(skill)
    summary = {
        "skills": len(skills),
        "active_total": sum(r.get("active", 0) for r in results),
        "high_total": sum(r.get("high", 0) for r in results),
        "suppressed_total": sum(r.get("suppressed", 0) for r in results),
        "failures": failures,
        "results": results,
    }
    return (1 if failures else 0), summary


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    root = Path(__file__).resolve().parent.parent
    if args[:1] == ["--sweep"]:
        report = preflight(root)
        if not report["pin_ok"] or not report["executable"]:
            print(
                f"skillspector pin mismatch: installed "
                f"{report['installed_version']!r}, pinned {PINNED_VERSION!r}; "
                "install the dev extra, never scan with an unpinned build",
                file=sys.stderr,
            )
            return 2
        rc, summary = sweep(root)
        for row in summary["results"]:
            if row.get("error"):
                print(f"{row['skill']}: ERROR {row['error']}")
            elif row["active"] or row["expired_baseline"]:
                print(
                    f"{row['skill']}: active={row['active']} "
                    f"high={row['high']} suppressed={row['suppressed']} "
                    f"expired={row['expired_baseline']}"
                )
        print(
            f"sweep: {summary['skills']} skills, "
            f"active={summary['active_total']} high={summary['high_total']} "
            f"suppressed={summary['suppressed_total']} "
            f"failures={summary['failures']}"
        )
        return rc
    if not args or args[0] == "--preflight":
        report = preflight(root)
        for key, value in report.items():
            print(f"{key}: {value}")
        return 0 if report["pin_ok"] else 2
    target_arg, _, scanner_args = args[0], None, args[1:]
    if scanner_args[:1] == ["--"]:
        scanner_args = scanner_args[1:]
    try:
        target = check_target(target_arg)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    report = preflight(root)
    if not report["pin_ok"]:
        print(
            f"skillspector pin mismatch: installed "
            f"{report['installed_version']!r}, pinned {PINNED_VERSION!r}; "
            "install the dev extra, never scan with an unpinned build",
            file=sys.stderr,
        )
        return 2
    if not report["executable"]:
        print("skillspector executable not on PATH", file=sys.stderr)
        return 2
    proc = subprocess.run(
        build_command(target, scanner_args),
        env=child_env(),
        check=False,
     timeout=900,)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
