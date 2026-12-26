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
gate remains non-blocking: recursive scans do not accept a
baseline, so it must not be described as a passed scan or turned
blocking until a per-skill baseline sweep is wired in.
"""
from __future__ import annotations

import importlib.metadata
import os
import shutil
import subprocess
import sys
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


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    root = Path(__file__).resolve().parent.parent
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
    )
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
