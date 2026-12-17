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
* native components — the lxml 6.1.3 win_amd64 wheel statically links
  libiconv/libxml2/libxslt/libexslt/zlib into ``etree.pyd``; those five
  are appended deterministically (``NATIVE_COMPONENTS`` below, versions
  verified 2026-12-12 against wheel headers + win-binaries assets) so
  the SBOM does not silently omit the only LGPL component (libiconv).
* ported upstream modules — the five F-line upstreams (Hermes,
  Paperclip, OpenClaw, Rakazo, OpenMausBot) register each ported
  module in ``src/integrations/<family>/SBOM-<family>.json``; those
  files are the source of truth and this script appends one CycloneDX
  component per module (14 total) deterministically, so regeneration
  never drops them. ``verify`` fails when any is missing or its
  upstream-commit version drifts.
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

#: lxml 6.1.3 cp312 win_amd64 wheel 静态链入 etree.pyd 的 native 组件。
#: 版本/许可证依据 2026-12-12 核实报告（wheel 随包头 + sdist 钉版 +
#: libxml2-win-binaries 2026.05.17 资产三路互证）；与
#: release-lock/release-gate/lgpl_materials.py 的 NATIVE_COMPONENTS 同口径，
#: 门禁逐项核对 SBOM 与此表一致。
NATIVE_COMPONENTS = (
    # (name, version, spdx license id, purl, embedded-in)
    ("libiconv", "1.17.1", "LGPL-2.1-only",
     "pkg:generic/libiconv@1.17.1", "lxml 6.1.3"),
    ("libxml2", "2.11.9", "MIT",
     "pkg:generic/libxml2@2.11.9", "lxml 6.1.3"),
    ("libxslt", "1.1.45", "MIT",
     "pkg:generic/libxslt@1.1.45", "lxml 6.1.3"),
    ("libexslt", "0.8.25", "MIT",
     "pkg:generic/libexslt@0.8.25", "lxml 6.1.3"),
    ("zlib", "1.3.2", "Zlib",
     "pkg:generic/zlib@1.3.2", "lxml 6.1.3"),
    # CPython 运行时整树随包（runtime/）：解释器本体与内置 bzip2
    # （_bz2.pyd），许可证全文在 runtime/LICENSE.txt。版本依据
    # bzip2/CPython 核查报告（2026-12-13）：CPython 3.12.14 /
    # bzip2 1.0.8。
    ("cpython", "3.12.14", "PSF-2.0",
     "pkg:generic/cpython@3.12.14", "runtime"),
    ("bzip2", "1.0.8", "bzip2-1.0.8",
     "pkg:generic/bzip2@1.0.8", "CPython 3.12.14 runtime"),
)


#: F 线五家上游移植登记（每家一份 per-module SBOM，源文件即真相源）。
PORTED_UPSTREAM_FAMILIES = (
    "hermes", "paperclip", "openclaw", "rakazo", "openmausbot",
)


def ported_components() -> list:
    """CycloneDX components for the 14 ported upstream modules.

    Read from ``src/integrations/<family>/SBOM-<family>.json`` so the
    root SBOM can never silently drift from the per-family
    registration (upstream repo/commit, license, feature flag,
    wiring status). Deterministic order: family order above, then
    module order as registered.
    """
    components = []
    for family in PORTED_UPSTREAM_FAMILIES:
        path = (REPO_ROOT / "src" / "integrations" / family
                / f"SBOM-{family}.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        upstream = data["upstream"]
        repository = str(upstream["repository"])
        commit = str(upstream["commit"])
        for module in data["modules"]:
            jarvis_path = str(module["jarvis_path"])
            stem = Path(jarvis_path).stem
            name = f"{family}/{stem}"
            purl = f"pkg:generic/jarvis-port-{family}-{stem.replace('_', '-')}@{commit}"
            license_id = str(module.get("license") or upstream["license"])
            # "Apache-2.0 (enterprise/ carve-out excluded)" 等登记口径
            # 归一为 SPDX id，carve-out 说明进 properties。
            spdx = license_id.split(" ", 1)[0]
            properties = [
                {"name": "liuhao:ported-from", "value": repository},
                {"name": "liuhao:upstream-commit", "value": commit},
                {"name": "liuhao:jarvis-path", "value": jarvis_path},
                {"name": "liuhao:upstream-paths",
                 "value": "; ".join(module.get("upstream_paths") or [])},
                {"name": "liuhao:feature-flag",
                 "value": str(module.get("feature_flag") or "")},
                {"name": "liuhao:wiring-status",
                 "value": str(module.get("wiring_status") or "")},
                {"name": "liuhao:license-file",
                 "value": f"src/integrations/{family}/LICENSE.txt"},
                {"name": "liuhao:notices-file",
                 "value": f"src/integrations/{family}/THIRD_PARTY_NOTICES.md"},
            ]
            if license_id != spdx:
                properties.append(
                    {"name": "liuhao:license-note", "value": license_id})
            notice_file = REPO_ROOT / "src" / "integrations" / family / "NOTICE.txt"
            if notice_file.is_file():
                properties.append(
                    {"name": "liuhao:notice-file",
                     "value": f"src/integrations/{family}/NOTICE.txt"})
            components.append({
                "type": "library",
                "bom-ref": purl,
                "name": name,
                "version": commit,
                "description": (
                    f"Ported from {upstream['project']} ({repository}) "
                    f"as {jarvis_path}; see "
                    f"src/integrations/{family}/THIRD_PARTY_NOTICES.md"
                ),
                "licenses": [{"license": {"id": spdx}}],
                "externalReferences": [
                    {"type": "vcs",
                     "url": f"https://github.com/{repository}"},
                    {"type": "distribution",
                     "url": f"https://github.com/{repository}/commit/{commit}"},
                ],
                "purl": purl,
                "properties": properties,
            })
    return components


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


def append_native_components(path: Path) -> None:
    """Append the lxml native components cyclonedx-py cannot see.

    Deterministic: fixed entries, sorted by name, reproducible output.
    Idempotent — existing native entries are replaced, never duplicated.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    native_names = {name for name, *_ in NATIVE_COMPONENTS}
    components = [
        c for c in data.get("components") or []
        if str(c.get("name") or "").strip().lower() not in native_names
    ]
    for name, version, license_id, purl, embedded_in in NATIVE_COMPONENTS:
        components.append({
            "type": "library",
            "bom-ref": purl,
            "name": name,
            "version": version,
            "licenses": [{"license": {"id": license_id}}],
            "purl": purl,
            "properties": [
                {"name": "liuhao:embedded-in", "value": embedded_in},
                {"name": "liuhao:link-mode", "value": "static"},
            ],
        })
    components.sort(key=lambda c: str(c.get("name") or "").lower())
    data["components"] = components
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def append_ported_components(path: Path) -> None:
    """Append the five-upstream ported modules cyclonedx-py cannot see.

    Deterministic and idempotent, same contract as
    :func:`append_native_components`: existing ported entries are
    replaced from the per-family SBOM registrations, never duplicated.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    ported = ported_components()
    ported_names = {c["name"] for c in ported}
    components = [
        c for c in data.get("components") or []
        if str(c.get("name") or "") not in ported_names
    ]
    components.extend(ported)
    components.sort(key=lambda c: str(c.get("name") or "").lower())
    data["components"] = components
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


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
    append_native_components(output)
    append_ported_components(output)


def verify(sbom_path: Path) -> int:
    """Verify SBOM vs requirements.txt (fatal) and vs uv.lock (reported)."""
    sbom = sbom_components(sbom_path)
    req = parse_requirements(REQUIREMENTS)
    native = {name: version for name, version, *_ in NATIVE_COMPONENTS}
    # sbom_components() keys are _norm()-ed (``_`` -> ``-``); match that.
    ported = {_norm(c["name"]): c["version"] for c in ported_components()}
    errors: list = []
    missing = sorted(set(req) - set(sbom))
    extra = sorted(set(sbom) - set(req) - set(native) - set(ported))
    ported_missing = sorted(set(ported) - set(sbom))
    ported_diff = sorted(
        (name, ported[name], sbom[name])
        for name in set(ported) & set(sbom)
        if ported[name] != sbom[name]
    )
    if ported_missing:
        errors.append(
            f"ported upstream components missing from SBOM: {ported_missing}")
    if ported_diff:
        errors.append(
            f"ported upstream component commit mismatch: {ported_diff}")
    native_missing = sorted(set(native) - set(sbom))
    native_diff = sorted(
        (name, native[name], sbom[name])
        for name in set(native) & set(sbom)
        if native[name] != sbom[name]
    )
    if native_missing:
        errors.append(f"native components missing from SBOM: {native_missing}")
    if native_diff:
        errors.append(f"native component version mismatch: {native_diff}")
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
    print(f"SBOM components: {len(sbom)}; requirements.txt pinned: {len(req)}; "
          f"native components: {len(native)}; "
          f"ported upstream components: {len(ported)}")
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("SBOM matches requirements.txt + native + ported upstream "
          "components exactly (names + versions).")
    # Cross-check vs uv.lock: pre-existing drift, reported not fatal.
    if UV_LOCK.exists():
        lock = parse_uv_lock(UV_LOCK)
        lock_missing = sorted(set(lock) - set(sbom) - set(native))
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
