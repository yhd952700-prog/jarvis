#!/usr/bin/env python3
"""Generate the real SBOM from the pinned requirements (FULLMARKS Step2 E26).

Before this script the shipped ``docs/compliance/sbom-cyclonedx.json``
was a stale snapshot copied verbatim by ``packaging/build_release.py``
(119 components, generated 2026-11-10 by ``sbom_audit.py``). This script
generates it for real with the CycloneDX toolchain (``cyclonedx-bom``)
from the pinned ``requirements.txt`` (``uv pip compile --universal``),
and verifies the result component-by-component:

* primary lock source — ``requirements.txt``: every pinned package must
  appear in the SBOM with the same version, and vice versa. Any drift
  fails the run (exit 1).
* cross-check — ``uv.lock``: reported, not fatal. The lockfile and the
  compiled requirements currently disagree (packages only in the lock,
  version diffs); that is a pre-existing repo inconsistency, recorded
  here instead of silently "fixed" by regenerating a lockfile — a lock
  resync changes dependency pins and is a separate decision.

Usage (repo root):
    python scripts/generate_sbom.py [--output PATH] [--check] [--verify-only]

``--check`` regenerates to a temp file and fails when the committed SBOM
differs (the CI Windows job's mode). Generation is reproducible
(``--output-reproducible``), so ``--check`` is a byte comparison.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = REPO_ROOT / "requirements.txt"
UV_LOCK = REPO_ROOT / "uv.lock"
PYPROJECT = REPO_ROOT / "pyproject.toml"
DEFAULT_OUTPUT = REPO_ROOT / "docs" / "compliance" / "sbom-cyclonedx.json"
SPEC_VERSION = "1.5"


def _norm(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def parse_requirements(path: Path) -> dict:
    """Pinned ``name==version`` lines (comments and ``-r`` includes skipped)."""
    out: dict = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        if "==" not in line:
            continue
        name, version = line.split("==", 1)
        version = version.split(";", 1)[0].strip()
        out[_norm(name)] = version
    return out


def parse_uv_lock(path: Path) -> dict:
    """``[[package]]`` blocks of uv.lock (name + version only)."""
    out: dict = {}
    text = path.read_text(encoding="utf-8")
    for block in re.split(r"\[\[package\]\]", text)[1:]:
        name = re.search(r'name = "([^"]+)"', block)
        version = re.search(r'version = "([^"]+)"', block)
        if name and version:
            out[_norm(name.group(1))] = version.group(1)
    return out


def sbom_components(path: Path) -> dict:
    """``{name: version}`` from a CycloneDX JSON SBOM."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("bomFormat") != "CycloneDX":
        raise ValueError(f"{path}: not a CycloneDX SBOM")
    out: dict = {}
    for component in data.get("components") or []:
        out[_norm(str(component.get("name") or ""))] = str(
            component.get("version") or ""
        )
    return out


def generate(output: Path) -> None:
    """Run cyclonedx-py (requirements input, never an env snapshot)."""
    cmd = [
        sys.executable, "-m", "cyclonedx_py", "requirements",
        "--pyproject", str(PYPROJECT),
        "--sv", SPEC_VERSION,
        "--output-reproducible",
        "--of", "JSON",
        "-o", str(output),
        str(REQUIREMENTS),
    ]
    print(f"generating SBOM: {' '.join(cmd)}", flush=True)
    completed = subprocess.run(cmd, capture_output=True, text=True)
    if completed.returncode != 0:
        print(completed.stdout, file=sys.stderr)
        print(completed.stderr, file=sys.stderr)
        raise SystemExit(f"cyclonedx-py failed (exit {completed.returncode})")
    if completed.stderr.strip():
        print(completed.stderr.strip(), file=sys.stderr)


def verify(sbom_path: Path) -> int:
    """Verify SBOM vs requirements.txt (fatal) and vs uv.lock (reported)."""
    sbom = sbom_components(sbom_path)
    req = parse_requirements(REQUIREMENTS)
    errors: list = []
    missing = sorted(set(req) - set(sbom))
    extra = sorted(set(sbom) - set(req))
    version_diff = sorted(
        (name, req[name], sbom[name])
        for name in set(req) & set(sbom)
        if req[name] != sbom[name]
    )
    if missing:
        errors.append(f"in requirements.txt but missing from SBOM: {missing}")
    if extra:
        errors.append(f"in SBOM but not in requirements.txt: {extra}")
    if version_diff:
        errors.append(f"version mismatch vs requirements.txt: {version_diff}")
    print(f"SBOM components: {len(sbom)}; requirements.txt pinned: {len(req)}")
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("SBOM matches requirements.txt exactly (names + versions).")
    # Cross-check vs uv.lock: pre-existing drift, reported not fatal.
    if UV_LOCK.exists():
        lock = parse_uv_lock(UV_LOCK)
        lock_missing = sorted(set(lock) - set(sbom))
        lock_diff = sorted(
            (name, lock[name], sbom[name])
            for name in set(lock) & set(sbom)
            if lock[name] != sbom[name]
        )
        print(f"uv.lock packages: {len(lock)}")
        if lock_missing or lock_diff:
            print(
                "WARNING: uv.lock disagrees with the SBOM "
                f"({len(lock_missing)} packages only in uv.lock, "
                f"{len(lock_diff)} version diffs) — pre-existing lock drift, "
                "not fixed by this script; a lock resync is a separate decision.",
                file=sys.stderr,
            )
            if lock_missing:
                print(f"  only in uv.lock: {lock_missing}", file=sys.stderr)
            if lock_diff:
                print(f"  version diffs (name, uv.lock, SBOM): {lock_diff}",
                      file=sys.stderr)
        else:
            print("uv.lock agrees with the SBOM.")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check", action="store_true",
        help="regenerate to a temp file and fail if the committed SBOM differs",
    )
    parser.add_argument(
        "--verify-only", action="store_true",
        help="only verify an existing SBOM file (no generation)",
    )
    args = parser.parse_args(argv)
    if args.verify_only:
        return verify(args.output)
    if args.check:
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "sbom-cyclonedx.json"
            generate(candidate)
            committed = args.output.read_bytes() if args.output.exists() else b""
            fresh = candidate.read_bytes()
            if committed != fresh:
                print(
                    f"FAIL: committed SBOM {args.output} differs from a fresh "
                    "generation; run scripts/generate_sbom.py to regenerate.",
                    file=sys.stderr,
                )
                return 1
            print(f"SBOM {args.output} matches a fresh generation.")
            return verify(args.output)
    generate(args.output)
    return verify(args.output)


if __name__ == "__main__":
    raise SystemExit(main())
