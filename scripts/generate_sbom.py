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
  component per registered module deterministically, so regeneration
  never drops them. ``verify`` fails when any is missing or its
  upstream-commit version drifts.
* dual-engine components — ``compliance/DUAL-ENGINE-SBOM.json`` is the
  registration truth for the bundled Node runtime, the first-party
  sidecar, and the five upstreams' dual-engine ports (sidecar TS +
  ``src/dual_engine/gate.py``), which are distinct from the
  ``src/integrations`` per-module ports above. This script appends
  them deterministically (union, no duplicates: CPython is already a
  native component and is not appended twice). ``verify`` fails when
  any is missing, drifts, or a component name is duplicated.
* frontend components — npm packages bundled into the workbench
  frontend chunks (``FRONTEND_COMPONENTS`` below) that cyclonedx-py
  cannot see from ``requirements.txt``. They were previously
  hand-appended to the committed SBOM by frontend batches, which
  made ``verify`` fail (in SBOM, in no category) and any fresh
  generation silently drop them. This script now appends them
  deterministically like the native components; ``verify`` fails
  when any is missing/drifts, and cross-checks every entry against
  its ``oss-registry.yaml`` registration (category ``frontend``,
  same version + license) so the table can never drift from the
  single registration ledger.
* dev-gate components — merge-gate security tools (``DEV_GATE_COMPONENTS``
  below: bandit + pip-audit, pyproject ``dev`` extra) that cyclonedx-py
  cannot see from ``requirements.txt`` because they are deliberately not
  in the runtime lock. Registered here with CycloneDX ``scope: excluded``
  + ``liuhao:category=dev-gate`` so the SBOM records them without claiming
  they ship in the product; ``verify`` cross-checks version + license
  against ``oss-registry.yaml`` (category ``security``).
* trimmed components — bundled engines installed ``--no-deps`` outside
  the declaration surface (``TRIMMED_COMPONENTS`` below: headroom-ai,
  whose declared litellm dependency is deliberately trimmed; its 9
  minimal dependencies are in the release lock via the
  ``context-compression`` extra and the body is pinned by
  ``packaging/prepare_release_venv.ps1``). Registered with
  ``liuhao:category=trimmed`` (shipped, no ``scope: excluded``);
  ``verify`` cross-checks version + license against
  ``oss-registry.yaml`` (category ``context-compression``).
* OSS face components — face 4-10 replacements (``OSS_FACE_COMPONENTS``
  below: chrome-devtools-mcp/promptfoo/echarts+zrender+tslib/
  scrapling/dbos+psycopg/gitleaks+trivy/biome) that cyclonedx-py
  cannot see from ``requirements.txt`` (npm presets, optional extras,
  CI gate binaries). Registered deterministically with honest
  CycloneDX ``scope`` (``excluded`` = preset/gate only, not bundled;
  ``optional`` = optional extra; none = frontend dependency);
  ``verify`` cross-checks version + license against each entry's
  ``oss-registry.yaml`` category so the table cannot drift.
* ci-npm components — CI-only locked npm install manifests
  (``packaging/ci-npm-*/package.json`` + ``package-lock.json``,
  zizmor adhoc-packages remediation): the generator reads every
  manifest, demands exact pins whose lock entry carries the same
  version, a license and an integrity hash, and stamps the
  already-registered SBOM component (matched by purl, scope
  ``excluded``) with ``liuhao:ci-npm-manifest`` /
  ``liuhao:ci-npm-locked-packages`` provenance. A ci-npm direct
  dependency with no registered component, or a pin/lock/SBOM
  version drift, fails generation and ``verify`` — a manifest
  change can no longer land without its SBOM companion regen
  (merge-gate CI 53307939206). Transitive lock packages stay out
  of the name-keyed SBOM partition, same calibre as the uv.lock
  extras above; their licenses/integrity live in the lockfiles.
* cross-check — ``uv.lock``: version diffs on shared packages are
  reported as drift. Packages only in the lock are expected (extras /
  dev / transitive surface the runtime SBOM deliberately excludes) and
  are counted, not warned. Runtime pins are capped in pyproject to the
  lock-tested surface (anthropic<1, openai<3 via dev garak caps) so
  requirements.txt cannot float to untested majors again.

Usage (repo root):
    python scripts/generate_sbom.py [--output PATH] [--check] [--verify-only]

``--check`` regenerates to a temp file and fails when the committed SBOM
differs (the CI Windows job's mode). Generation is reproducible
(``--output-reproducible``), so ``--check`` is a byte comparison.

Cross-platform determinism: the final write goes through
:func:`_write_sbom`, which emits LF-only UTF-8 bytes on every platform
(plain ``Path.write_text`` translates ``\\n`` to CRLF on Windows, while
``.gitattributes`` checks the committed SBOM out as LF — that mismatch
alone made the Windows ``--check`` fail on every line), normalises CR
characters that a CRLF checkout of ``requirements.txt`` could leak into
cyclonedx-py's per-component descriptions, drops the hashed lock's
``--hash=`` tokens cyclonedx-py joins into those descriptions (the
structured ``externalReferences[].hashes`` are kept), normalises
ported-module
paths to forward slashes, and sorts components/dependencies with
explicit tie-breakers. The byte comparison itself is unchanged.

Root-component license: the project's own license is
distribution-specific (``Proprietary`` in this tree, ``MIT`` in the
open-source snapshot whose sync rewrites the pyproject license line),
and cyclonedx-py only emits it when it recognises an SPDX id — so the
same committed SBOM could never byte-match a fresh generation under
both pyproject calibres. The canonical write therefore drops
``licenses`` from the root (``metadata.component``) only: the root
license is governed by the repo ``LICENSE`` file of each
distribution, while every third-party component's licenses are kept
exactly as generated/registered.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from src.common.sbom_value import judged_sbom_text  # noqa: E402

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
    # 增量去重引擎官方单 exe 随包（B09，runtime-restic/restic.exe）：
    # 钉版与归档 sha256 见 packaging/restic-manifest.json，
    # BSD-2 全文随包于 runtime-restic/LICENSE。
    ("restic", "0.20.0", "BSD-2-Clause",
     "pkg:generic/restic@0.20.0", "runtime-restic"),
)


#: F 线五家上游移植登记（每家一份 per-module SBOM，源文件即真相源）。
PORTED_UPSTREAM_FAMILIES = (
    "hermes", "paperclip", "openclaw", "rakazo", "openmausbot",
)


_HASH_TOKEN = re.compile(r"\s+--hash=[^\s]+")


def _normalize_text(value: str) -> str:
    """CRLF/CR -> LF, trailing line breaks stripped, hash tokens dropped.

    SBOM string fields are line-oriented (names, versions, one-line
    descriptions such as cyclonedx-py's ``requirements line N: ...``);
    a CRLF checkout of an input file must not leak ``\\r`` into them.

    Since ``requirements.txt`` became a hashed lock
    (``uv pip compile --generate-hashes``), cyclonedx-py also joins
    every ``--hash=sha256:...`` continuation into the component
    description, duplicating the structured
    ``externalReferences[].hashes`` it already emits and bloating the
    SBOM by ~1MB (CI 51955255380 Windows SBOM Repro: committed
    1,289,064 bytes vs fresh 2,288,486). The canonical description
    keeps the pin line only; the hashes stay in their structured
    field, so no supply-chain information is lost.
    """
    value = value.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    return _HASH_TOKEN.sub("", value)


def _canonicalize(obj):
    """Recursively normalise every string in a parsed SBOM document."""
    if isinstance(obj, str):
        return _normalize_text(obj)
    if isinstance(obj, dict):
        return {key: _canonicalize(value) for key, value in obj.items()}
    if isinstance(obj, list):
        return [_canonicalize(value) for value in obj]
    return obj


def _write_sbom(path: Path, data: dict) -> None:
    """Write *data* as the canonical SBOM bytes, identical on any OS.

    LF-only UTF-8 via ``write_bytes`` (never text mode: Windows would
    translate to CRLF), CR-normalised strings, and components /
    dependencies sorted with explicit tie-breakers so input ordering
    (cyclonedx-py internals, hash seed, platform) cannot leak through.
    Key order is left as constructed — same pinned toolchain, same
    insertion order — which keeps this byte-identical to the committed
    SBOM when the content matches.
    """
    data = _canonicalize(data)
    # Root component only: drop the project's own licenses (see module
    # docstring). Third-party components keep theirs untouched.
    metadata = data.get("metadata")
    if isinstance(metadata, dict):
        root = metadata.get("component")
        if isinstance(root, dict):
            root.pop("licenses", None)
    components = data.get("components") or []
    components.sort(key=lambda c: (
        str(c.get("name") or "").lower(),
        str(c.get("bom-ref") or ""),
        str(c.get("version") or ""),
    ))
    data["components"] = components
    dependencies = data.get("dependencies")
    if isinstance(dependencies, list):
        for dep in dependencies:
            if isinstance(dep, dict) and isinstance(dep.get("dependsOn"), list):
                dep["dependsOn"] = sorted(str(ref) for ref in dep["dependsOn"])
        dependencies.sort(key=lambda d: str(d.get("ref") or "")
                          if isinstance(d, dict) else "")
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path.write_bytes(payload.encode("utf-8"))


def ported_components() -> list:
    """CycloneDX components for the registered ported upstream modules.

    Read from ``src/integrations/<family>/SBOM-<family>.json`` so the
    root SBOM can never silently drift from the per-family
    registration (upstream repo/commit, license, feature flag,
    wiring status). Deterministic order: family order above, then
    module order as registered.

    Registration contract (backend-five batch2 shard C, 2026-12-19;
    applies to every new port, wherever the ported code lands):
    ``jarvis_path`` is exactly one real repo-relative ``.py`` file --
    never a compound "a.py + b.py" string (that produced a garbage
    component stem and broke the is-file guard); multi-file ports list
    every file in ``jarvis_paths`` with ``jarvis_path`` as the primary;
    a port whose primary file is ``__init__.py`` (or otherwise not
    uniquely named) registers an explicit ``component_name`` used for
    the CycloneDX component name/purl. ``enterprise/`` and commercial
    ``license-*`` upstream code are never registered as usable ports.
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
            # Registration paths are repo-relative POSIX paths; normalise
            # separators so a backslash-written registration (or a Windows
            # Path round-trip) cannot change the SBOM bytes.
            jarvis_path = str(module["jarvis_path"]).replace("\\", "/")
            if " " in jarvis_path or not jarvis_path.endswith(".py"):
                raise ValueError(
                    f"{family}: jarvis_path must be one real .py file, "
                    f"got {jarvis_path!r}; list extra files in "
                    "jarvis_paths instead")
            for upstream_path in module.get("upstream_paths") or []:
                upstream_posix = str(upstream_path).replace("\\", "/")
                if (upstream_posix.startswith("enterprise/")
                        or "/enterprise/" in upstream_posix
                        or PurePosixPath(upstream_posix).name.startswith(
                            "license-")):
                    raise ValueError(
                        f"{family}: forbidden upstream path registered "
                        f"as usable port: {upstream_posix!r}")
            stem = str(module.get("component_name")
                       or PurePosixPath(jarvis_path).stem)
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
                {"name": "liuhao:jarvis-paths",
                 "value": "; ".join(
                     str(p).replace("\\", "/")
                     for p in module.get("jarvis_paths") or [jarvis_path])},
                {"name": "liuhao:upstream-paths",
                 "value": "; ".join(
                     str(p).replace("\\", "/")
                     for p in module.get("upstream_paths") or [])},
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


DUAL_ENGINE_SBOM = REPO_ROOT / "compliance" / "DUAL-ENGINE-SBOM.json"
DUAL_ENGINE_MANIFEST = REPO_ROOT / "packaging" / "dual-engine-manifest.json"
OSS_REGISTRY = REPO_ROOT / "oss-registry.yaml"

#: 前端 bundle npm 组件（cyclonedx-py 从 requirements 看不见）。
#: 版本/许可证/来源依据 oss-registry.yaml 同名 frontend 登记 +
#: frontend/package.json/package-lock.json 实测；verify 逐项与
#: oss-registry 交叉核对，登记漂移即红，不造第二账本。
#: (name, version, spdx license id, purl, description, source, embedded-in)
_FRONTEND_LOG_VIEWER_DESC = (
    "Frontend lazy log viewer chunk dependency "
    "(ui2-workbench/assets/log-viewer.js, dynamic import from /ui2 "
    "when a log face opens; virtual scrolling + ANSI parsing, "
    "sanitized lines only)")
_FRONTEND_ISLANDS_DESC = (
    "Frontend islands bundle dependency (data table / calendar "
    "timeline, 2026-12-19 fe-suggest-b table-calendar)")
_FRONTEND_RICH_TEXT_EMBEDDED = "ui2-clean/assets/rich-text.js lazy chunk"
FRONTEND_COMPONENTS = (
    ("@tanstack/react-virtual", "3.15.4", "MIT",
     "pkg:npm/%40tanstack/react-virtual@3.15.4",
     _FRONTEND_LOG_VIEWER_DESC, "https://github.com/TanStack/virtual",
     None),
    ("@tanstack/virtual-core", "3.22.2", "MIT",
     "pkg:npm/%40tanstack/virtual-core@3.22.2",
     _FRONTEND_LOG_VIEWER_DESC, "https://github.com/TanStack/virtual",
     None),
    ("anser", "2.4.0", "MIT",
     "pkg:npm/anser@2.4.0",
     _FRONTEND_LOG_VIEWER_DESC, "https://github.com/IonicaBizau/anser",
     None),
    ("react-markdown", "10.1.0", "MIT",
     "pkg:npm/react-markdown@10.1.0",
     None, None, _FRONTEND_RICH_TEXT_EMBEDDED),
    ("remark-gfm", "4.0.1", "MIT",
     "pkg:npm/remark-gfm@4.0.1",
     None, None, _FRONTEND_RICH_TEXT_EMBEDDED),
    ("lowlight", "3.3.0", "MIT",
     "pkg:npm/lowlight@3.3.0",
     None, None, _FRONTEND_RICH_TEXT_EMBEDDED),
    ("hast-util-to-jsx-runtime", "2.3.7", "MIT",
     "pkg:npm/hast-util-to-jsx-runtime@2.3.7",
     None, None, _FRONTEND_RICH_TEXT_EMBEDDED),
    ("highlight.js", "11.11.2", "BSD-3-Clause",
     "pkg:npm/highlight.js@11.11.2",
     None, None, _FRONTEND_RICH_TEXT_EMBEDDED),
    ("@fullcalendar/core", "6.1.22", "MIT",
     "pkg:npm/@fullcalendar/core@6.1.22",
     _FRONTEND_ISLANDS_DESC, "https://github.com/fullcalendar/fullcalendar",
     None),
    ("@fullcalendar/daygrid", "6.1.22", "MIT",
     "pkg:npm/@fullcalendar/daygrid@6.1.22",
     _FRONTEND_ISLANDS_DESC, "https://github.com/fullcalendar/fullcalendar",
     None),
    ("@fullcalendar/list", "6.1.22", "MIT",
     "pkg:npm/@fullcalendar/list@6.1.22",
     _FRONTEND_ISLANDS_DESC, "https://github.com/fullcalendar/fullcalendar",
     None),
    ("@fullcalendar/react", "6.1.22", "MIT",
     "pkg:npm/@fullcalendar/react@6.1.22",
     _FRONTEND_ISLANDS_DESC, "https://github.com/fullcalendar/fullcalendar",
     None),
    ("@tanstack/react-table", "8.21.3", "MIT",
     "pkg:npm/@tanstack/react-table@8.21.3",
     _FRONTEND_ISLANDS_DESC, "https://github.com/TanStack/table",
     None),
    # ci-l 2026-12-22: @tanstack/table-core (react-table transitive,
    # package-lock 8.21.3 MIT) was unregistered, so the committed
    # SBOM omitted a shipped frontend component (virtual-core is
    # the registered precedent for transitive cores).
    ("@tanstack/table-core", "8.21.3", "MIT",
     "pkg:npm/%40tanstack/table-core@8.21.3",
     _FRONTEND_ISLANDS_DESC, "https://github.com/TanStack/table",
     None),
    # ci-i 2026-12-21: xterm terminal + file-preview chunk deps were
    # registered in oss-registry/package-lock but missing here, so the
    # committed SBOM silently omitted shipped frontend components.
    ("@xterm/xterm", "6.0.0", "MIT",
     "pkg:npm/%40xterm/xterm@6.0.0",
     "Frontend lazy xterm terminal chunk dependency "
     "(ui2-clean/assets/xterm-terminal.js)",
     "https://github.com/xtermjs/xterm.js", None),
    ("@xterm/addon-fit", "0.11.0", "MIT",
     "pkg:npm/%40xterm/addon-fit@0.11.0",
     "Frontend lazy xterm terminal chunk dependency "
     "(ui2-clean/assets/xterm-terminal.js)",
     "https://github.com/xtermjs/xterm.js", None),
    ("pdfjs-dist", "6.5.438", "Apache-2.0",
     "pkg:npm/pdfjs-dist@6.5.438",
     "Frontend lazy file-preview chunk dependency "
     "(ui2-clean/assets/file-preview.js)",
     "https://github.com/mozilla/pdf.js", None),
    ("read-excel-file", "9.3.32", "MIT",
     "pkg:npm/read-excel-file@9.3.32",
     "Frontend lazy file-preview chunk dependency "
     "(ui2-clean/assets/file-preview.js)",
     "https://gitlab.com/catamphetamine/read-excel-file", None),
    ("papaparse", "5.7.2", "MIT",
     "pkg:npm/papaparse@5.7.2",
     "Frontend lazy file-preview chunk dependency "
     "(ui2-clean/assets/file-preview.js)",
     "https://github.com/mholt/PapaParse", None),
    ("fflate", "0.8.4", "MIT", "pkg:npm/fflate@0.8.4",
     "Frontend lazy file-preview chunk transitive dependency",
     None, "ui2-clean/assets/file-preview.js lazy chunk"),
    ("saxen", "12.1.0", "MIT", "pkg:npm/saxen@12.1.0",
     "Frontend lazy file-preview chunk transitive dependency",
     None, "ui2-clean/assets/file-preview.js lazy chunk"),
    ("unzipper-esm", "0.13.3", "MIT", "pkg:npm/unzipper-esm@0.13.3",
     "Frontend lazy file-preview chunk transitive dependency",
     None, "ui2-clean/assets/file-preview.js lazy chunk"),
    ("worker-f", "0.1.26", "MIT", "pkg:npm/worker-f@0.1.26",
     "Frontend lazy file-preview chunk transitive dependency",
     None, "ui2-clean/assets/file-preview.js lazy chunk"),
    ("three", "0.188.0", "MIT",
     "pkg:npm/three@0.188.0",
     "Frontend lazy 3D Living office chunk dependency "
     "(ui2-workbench/assets/living-3d.js, dynamic import on "
     "opening the 3D office secondary view only)",
     "https://github.com/mrdoob/three.js",
     None),
)


def frontend_components() -> list:
    """CycloneDX components for the bundled frontend npm packages.

    Deterministic, same contract as the native components: fixed
    entries from ``FRONTEND_COMPONENTS``, each tagged
    ``liuhao:category=frontend`` so the classification is visible in
    the SBOM itself, not only in this script.
    """
    components = []
    for name, version, license_id, purl, description, source, embedded \
            in FRONTEND_COMPONENTS:
        properties = [{"name": "liuhao:category", "value": "frontend"}]
        if embedded:
            properties.append(
                {"name": "liuhao:embedded-in", "value": embedded})
        component = {
            "type": "library",
            "bom-ref": purl,
            "name": name,
            "version": version,
        }
        if description:
            component["description"] = description
        component["purl"] = purl
        component["licenses"] = [{"license": {"id": license_id}}]
        if source:
            component["externalReferences"] = [
                {"type": "vcs", "url": source}]
        component["properties"] = properties
        components.append(component)
    return components


#: 开发门禁工具（pyproject dev extra，能力差距 P0-5）：只进合并门
#: scripts/security_gate.py，不进运行期依赖/requirements/安装包。
#: SBOM 以 scope=excluded 登记（记录存在、不冒充随包分发）；
#: 版本/许可证依据 oss-registry.yaml 同名 security 登记，verify 交叉核对。
#: (name, version, spdx license id, purl, description, source)
DEV_GATE_COMPONENTS = (
    ("bandit", "1.9.4", "Apache-2.0",
     "pkg:pypi/bandit@1.9.4",
     "Development merge-gate tool only (Python static security scan, "
     "scripts/security_gate.py); not shipped in the product",
     "https://github.com/PyCQA/bandit"),
    ("pip-audit", "2.10.1", "Apache-2.0",
     "pkg:pypi/pip-audit@2.10.1",
     "Development merge-gate tool only (dependency vulnerability scan, "
     "scripts/security_gate.py); not shipped in the product",
     "https://github.com/pypa/pip-audit"),
)


def dev_gate_components() -> list:
    """CycloneDX components for the dev-extra merge-gate tools.

    Deterministic, same contract as the frontend components, plus
    ``scope: excluded``: CycloneDX semantics for "known to the build,
    not part of the delivered product".
    """
    components = []
    for name, version, license_id, purl, description, source \
            in DEV_GATE_COMPONENTS:
        components.append({
            "type": "library",
            "bom-ref": purl,
            "name": name,
            "version": version,
            "description": description,
            "scope": "excluded",
            "purl": purl,
            "licenses": [{"license": {"id": license_id}}],
            "externalReferences": [{"type": "vcs", "url": source}],
            "properties": [
                {"name": "liuhao:category", "value": "dev-gate"}],
        })
    return components


#: 裁剪式随包引擎本体（2026-12-22 第一梯队A）：headroom-ai 声明硬依赖
#: litellm（69 包）而 compress 管线实测不需要，故本体绝不进 pyproject
#: 声明面/requirements.txt，由 prepare_release_venv.ps1 按锁装后
#: --no-deps 钉版 0.46.0 装入发布 venv、stage_payload EXPLICIT_DISTS
#: 带进 payload。cyclonedx-py 从 requirements 看不到它，SBOM 以
#: trimmed 登记（随包分发，不标 excluded）；版本/许可证依据
#: oss-registry.yaml context-compression 登记，verify 交叉核对。
#: (name, version, spdx license id, purl, description, source)
TRIMMED_COMPONENTS = (
    ("headroom-ai", "0.46.0", "Apache-2.0",
     "pkg:pypi/headroom-ai@0.46.0",
     "Tool-output context compression engine, bundled trimmed: "
     "installed --no-deps (declared litellm dependency trimmed, "
     "9 minimal dependencies in the release lock); proxy/wrap/MCP "
     "surfaces not used",
     "https://github.com/headroomlabs-ai/headroom"),
)


def trimmed_components() -> list:
    """CycloneDX components for the trimmed bundled engines.

    Deterministic, same contract as :func:`dev_gate_components`
    minus ``scope: excluded``: these ship in the product.
    """
    components = []
    for name, version, license_id, purl, description, source \
            in TRIMMED_COMPONENTS:
        components.append({
            "type": "library",
            "bom-ref": purl,
            "name": name,
            "version": version,
            "description": description,
            "purl": purl,
            "licenses": [{"license": {"id": license_id}}],
            "externalReferences": [
                {"type": "vcs", "url": source}],
            "properties": [
                {"name": "liuhao:category", "value": "trimmed"}],
        })
    return components


#: OSS 逐面换开源面 4-10 组件（2026-12-31 配套线）：npm 预置/可选
#: extra/CI 门禁二进制，cyclonedx-py 从 requirements 看不见。此前
#: 五条件配套△欠 SBOM 登记，本表确定性补齐；scope 如实标
#: excluded=预置/门禁不随包、optional=可选 extra、无=前端依赖。
#: 版本/许可证依据 oss-registry.yaml 各自 category 登记，verify
#: 逐项交叉核对，登记漂移即红。tslib 锁内双版本（顶层 2.9.1、
#: echarts/zrender 嵌套 2.3.0），SBOM 同名只登记顶层并在描述
#: 明示嵌套版，不造重复组件。
#: (name, version, spdx license/expression, purl, description,
#:  source, registry category, scope or None)
OSS_FACE_COMPONENTS = (
    ("chrome-devtools-mcp", "1.17.0", "BSD-3-Clause",
     "pkg:npm/chrome-devtools-mcp@1.17.0",
     "OSS face 4 browser DevTools inspection preset (npx pinned, "
     "hardened, default disabled); not bundled",
     "https://github.com/ChromeDevTools/chrome-devtools-mcp",
     "browser-automation", "excluded"),
    ("promptfoo", "0.128.0", "MIT",
     "pkg:npm/promptfoo@0.128.0",
     "OSS face 5 evaluation assertion suite (official config, "
     "tools-verify CI); not bundled",
     "https://github.com/promptfoo/promptfoo",
     "evaluation", "excluded"),
    ("echarts", "6.1.0", "Apache-2.0",
     "pkg:npm/echarts@6.1.0",
     "OSS face 6 chart rendering, official SSR SVG "
     "(frontend/package.json exact pin)",
     "https://github.com/apache/echarts",
     "tool", None),
    ("zrender", "6.1.0", "BSD-3-Clause",
     "pkg:npm/zrender@6.1.0",
     "OSS face 6 echarts rendering engine transitive "
     "(frontend/package-lock.json)",
     "https://github.com/ecomfe/zrender",
     "tool", None),
    ("tslib", "2.9.1", "0BSD",
     "pkg:npm/tslib@2.9.1",
     "Frontend TypeScript helpers (package-lock top-level 2.9.1; "
     "echarts/zrender nest tslib 2.3.0 in the same lock)",
     "https://github.com/microsoft/tslib",
     "frontend", None),
    ("scrapling", "0.5.4", "BSD-3-Clause",
     "pkg:pypi/scrapling@0.5.4",
     "OSS face 7 web crawl preset (official Fetcher + adaptive "
     "Selector, tools-verify POC); not bundled",
     "https://github.com/D4Vinci/Scrapling",
     "web-crawl", "excluded"),
    ("dbos", "3.9.0", "MIT",
     "pkg:pypi/dbos@3.9.0",
     "OSS face 8 durable workflow checkpoint, optional [dbos] "
     "extra exact pin, default disabled",
     "https://github.com/dbos-inc/dbos-transact-py",
     "workflow", "optional"),
    ("psycopg", "3.3.8", "LGPL-3.0-only",
     "pkg:pypi/psycopg@3.3.8",
     "PostgreSQL driver, optional extra / dbos hard transitive "
     "(uv.lock 3.3.8); not in default bundle",
     "https://github.com/psycopg/psycopg",
     "workflow", "optional"),
    ("gitleaks", "8.30.1", "MIT",
     "pkg:github/gitleaks/gitleaks@v8.30.1",
     "OSS face 10 secret-scan CI/pre-commit gate binary "
     "(official tarball sha256 pinned); not shipped",
     "https://github.com/gitleaks/gitleaks",
     "tooling", "excluded"),
    ("trivy", "0.77.0", "Apache-2.0",
     "pkg:github/aquasecurity/trivy@v0.77.0",
     "OSS face 10 vulnerability-scan CI gate image "
     "(official digest pinned); not shipped",
     "https://github.com/aquasecurity/trivy",
     "tooling", "excluded"),
    ("biome", "2.6.12", "MIT OR Apache-2.0",
     "pkg:npm/%40biomejs/biome@2.6.12",
     "JS toolchain winner dev preset (@biomejs/biome exact pin "
     "in frontend/package.json); not bundled in product",
     "https://github.com/biomejs/biome",
     "frontend-tooling", "excluded"),
    ("tuf", "7.0.1", "MIT OR Apache-2.0",
     "pkg:pypi/tuf@7.0.1",
     "OSS face python-tuf secure update metadata, optional [tuf] "
     "extra exact pin, ngclient.Updater single exit; not in "
     "default bundle",
     "https://github.com/theupdateframework/python-tuf",
     "security", "optional"),
    ("opensandbox", "1.3.2", "Apache-2.0",
     "pkg:pypi/opensandbox@1.3.2",
     "OSS sandbox face whole official server+SDK, optional "
     "[sandbox] extra exact pin, single exit; server not bundled",
     "https://github.com/opensandbox-group/OpenSandbox",
     "sandbox", "optional"),
    ("pi-coding-agent", "1.11.0", "MIT",
     "pkg:npm/%40earendil-works/pi-coding-agent@1.11.0",
     "OSS Pi coding-harness face whole official npm set "
     "(pi-verify Actions RPC POC, status single exit); "
     "not bundled",
     "https://github.com/earendil-works/pi",
     "agent-harness", "excluded"),
    ("lark-cli", "1.0.102", "MIT",
     "pkg:npm/%40larksuite/cli@1.0.102",
     "OSS Feishu official CLI face whole official npm set "
     "(feishu-cli-verify Actions account-free POC, status "
     "single exit); not bundled, no real account",
     "https://github.com/larksuite/cli",
     "chat-channel", "excluded"),
    ("discord.py", "2.7.1", "MIT",
     "pkg:pypi/discord.py@2.7.1",
     "OSS Discord channel face whole official set optional "
     "[channels] extra exact pin (chat-channels-verify Actions "
     "account-free POC, status single exit); not bundled, "
     "no real account",
     "https://github.com/Rapptz/discord.py",
     "chat-channel", "optional"),
    ("slack_sdk", "3.53.0", "MIT",
     "pkg:pypi/slack_sdk@3.53.0",
     "OSS Slack official SDK face whole official set optional "
     "[channels] extra exact pin (chat-channels-verify Actions "
     "account-free POC, status single exit); not bundled, "
     "no real account",
     "https://github.com/slackapi/python-slack-sdk",
     "chat-channel", "optional"),
    ("aiogram", "3.34.0", "MIT",
     "pkg:pypi/aiogram@3.34.0",
     "OSS Telegram channel face whole official set optional "
     "[channels] extra exact pin (chat-channels-verify Actions "
     "account-free POC, status single exit); not bundled, "
     "no real account",
     "https://github.com/aiogram/aiogram",
     "chat-channel", "optional"),
    ("otel-collector-contrib", "0.167.0", "Apache-2.0",
     "pkg:docker/otel/opentelemetry-collector-contrib@0.167.0",
     "OSS OTel pipeline face whole official contrib image "
     "exact pin (otel-collector-verify Actions POC prepared, "
     "status single exit); not bundled, no backend",
     "https://github.com/open-telemetry/opentelemetry-collector-contrib",
     "observability", "excluded"),
    ("github-mcp-server", "2.4.2", "MIT",
     "pkg:docker/github/github-mcp-server@2.4.2",
     "OSS github-mcp winner whole official Docker image "
     "digest-pinned read-only preset (github-mcp-verify "
     "Actions token-free POC, status single exit); not "
     "bundled, no token connected",
     "https://github.com/github/github-mcp-server",
     "mcp", "excluded"),
    ("keycloak", "26.8.4", "Apache-2.0",
     "pkg:docker/keycloak/keycloak@26.8.4",
     "OSS identity winner whole official Docker image "
     "exact tag pin (identity-secrets-verify Actions OIDC "
     "POC, status single exit); not bundled, no realm",
     "https://github.com/keycloak/keycloak",
     "identity", "excluded"),
    ("infisical", "v0.167.32", "MIT",
     "pkg:docker/infisical/infisical@v0.167.32",
     "OSS secrets winner whole official Docker image "
     "exact tag pin + PostgreSQL + Redis, ee/ off "
     "(identity-secrets-verify Actions POC, status single "
     "exit); not bundled, no account or secret",
     "https://github.com/Infisical/infisical",
     "secrets", "excluded"),
    ("polars", "2.2.0", "MIT",
     "pkg:pypi/polars@2.2.0",
     "OSS data winner whole official PyPI package exact "
     "pin in optional dataframe extra (backup-data-verify "
     "Actions lazy/SQL/parquet POC, status single exit); "
     "not in default bundle, no user data",
     "https://github.com/pola-rs/polars",
     "data", "optional"),
    ("duckdb", "2.0.1", "MIT",
     "pkg:pypi/duckdb@2.0.1",
     "OSS data engine batch 18 SQL analytics aggregation "
     "authority over usage ledger, analytics extra exact "
     "lock pin (tools-verify Actions SQL/quantile/parquet "
     "POC, single exit analytics_query, duckdb-check "
     "entry); not in default bundle, SQLite ledger truth",
     "https://github.com/duckdb/duckdb",
     "data-analysis", "optional"),
    ("langgraph", "1.3.6", "MIT",
     "pkg:pypi/langgraph@1.3.6",
     "OSS agent graph batch 19 whole official StateGraph/"
     "checkpoint/interrupt POC pinned preset (tools-verify "
     "Actions, single exit langgraph_status, langgraph-check "
     "entry); not a direct runtime dependency, not bundled, "
     "B-15 shadow stays deleted, Jarvis agent loop authority",
     "https://github.com/langchain-ai/langgraph",
     "agent", "excluded"),
    ("temporalio", "1.38.0", "MIT",
     "pkg:pypi/temporalio@1.38.0",
     "OSS durable/messaging batch 20 whole official workflow/"
     "activity/signal/query POC pinned preset (tools-verify "
     "Actions, single exit temporal_status, temporal-check "
     "entry); not a direct runtime dependency, not bundled, "
     "DBOS sole durable checkpoint face, no server cluster",
     "https://github.com/temporalio/sdk-python",
     "workflow", "excluded"),
    ("pipecat-ai", "1.19.0", "BSD-2-Clause",
     "pkg:pypi/pipecat-ai@1.19.0",
     "OSS realtime voice batch 21 whole official pipeline/"
     "worker/runner POC pinned preset (tools-verify Actions, "
     "single exit pipecat_status, pipecat-check entry); not a "
     "direct runtime dependency, not bundled, shipped voice "
     "pipeline sole realtime authority",
     "https://github.com/pipecat-ai/pipecat",
     "voice", "excluded"),
    ("livekit-agents", "1.9.8", "Apache-2.0",
     "pkg:pypi/livekit-agents@1.9.8",
     "OSS realtime voice batch 21 whole official Agent/"
     "ChatContext/function_tool POC pinned preset "
     "(tools-verify Actions, single exit "
     "livekit_agents_status, livekit-agents-check entry); "
     "not a direct runtime dependency, not bundled, "
     "livekit-api shipped room/token SDK",
     "https://github.com/livekit/agents",
     "voice", "excluded"),
    ("ollama", "0.40.26", "MIT",
     "pkg:github/ollama/ollama@v0.40.26",
     "OSS local inference batch 22 whole official binary "
     "serve/pull/generate POC pinned preset (tools-verify "
     "Actions, single exit ollama_status, ollama-check "
     "entry); not bundled, tiny CI-only model weights, "
     "shipped provider layer sole model authority",
     "https://github.com/ollama/ollama",
     "local-inference", "excluded"),
    ("llama.cpp", "b13895", "MIT",
     "pkg:github/ggml-org/llama.cpp@b13895",
     "OSS local inference batch 22 whole official "
     "llama-server POC pinned preset (tools-verify Actions, "
     "single exit llama_cpp_status, llama-cpp-check entry); "
     "not bundled, llama-cpp-python optional local-model "
     "extra, no second model authority",
     "https://github.com/ggml-org/llama.cpp",
     "local-inference", "excluded"),
    ("@react-three/fiber", "8.18.0", "MIT",
     "pkg:npm/%40react-three/fiber@8.18.0",
     "OSS 3d frontend batch 23 React renderer preset over "
     "three (sole shipped 3D engine 0.188.0), whole official "
     "headless POC via @react-three/test-renderer 8.2.4 "
     "CI-only (tools-verify Actions, single exit r3f_status, "
     "r3f-check entry); not a frontend dependency, not "
     "bundled, no second scene authority",
     "https://github.com/pmndrs/react-three-fiber",
     "frontend-3d", "excluded"),
    ("deno", "2.9.10", "MIT",
     "pkg:github/denoland/deno@v2.9.10",
     "OSS runtime/solver batch 24 JS/TS runtime preset "
     "proven whole in Actions POC (sha256-pinned official "
     "zip, TypeScript run permission fail-closed, single "
     "exit deno_status, deno-check entry); not bundled, "
     "Node 24.24.0 sole JS runtime authority, no second "
     "runtime authority",
     "https://github.com/denoland/deno",
     "js-runtime", "excluded"),
    ("ortools", "9.15.6755", "Apache-2.0",
     "pkg:pypi/ortools@9.15.6755",
     "OSS runtime/solver batch 24 optimization preset "
     "proven whole in Actions POC (hash-pinned wheel "
     "closure, CP-SAT + GLOP cross-check, single exit "
     "ortools_status, ortools-check entry); not a runtime "
     "dependency, not bundled, no solver authority",
     "https://github.com/google/or-tools",
     "optimization", "excluded"),
    ("pywhispercpp", "1.5.3", "MIT",
     "pkg:pypi/pywhispercpp@1.5.3",
     "OSS eval/stt-fallback batch 25 whisper.cpp binding "
     "proven whole in Actions POC (sha256-pinned ggml-tiny.en "
     "model + official jfk.wav, opik metrics cross-check, "
     "single exit whisper_cpp_status, whisper-cpp-check "
     "entry); voice extra exact pin, model weights not "
     "bundled, faster-whisper sole shipped STT authority, "
     "fallback only no second STT authority",
     "https://github.com/absadiki/pywhispercpp",
     "model", "optional"),
    ("tauri", "2.13.1", "Apache-2.0 OR MIT",
     "pkg:npm/%40tauri-apps/cli@2.13.1",
     "OSS desktop/mesh batch 26 desktop-shell preset "
     "proven whole in Actions POC (official CLI init + "
     "no-bundle build, single exit tauri_status, "
     "tauri-check entry); not bundled, pywebview sole "
     "shipped desktop shell authority, no second shell",
     "https://github.com/tauri-apps/tauri",
     "desktop-shell", "excluded"),
    ("netbird", "0.86.1", "BSD-3-Clause",
     "pkg:github/netbirdio/netbird@v0.86.1",
     "OSS desktop/mesh batch 26 mesh client preset proven "
     "whole in Actions POC (sha256-pinned official client "
     "tarball, version/help surface, status fail-closed, "
     "single exit netbird_status, netbird-check entry); "
     "client only -- management/signal/relay/combined "
     "AGPLv3 server excluded, not bundled, no mesh joined",
     "https://github.com/netbirdio/netbird",
     "mesh-vpn", "excluded"),
    ("google-workspace-cli", "0.22.5", "Apache-2.0",
     "pkg:github/googleworkspace/cli@v0.22.5",
     "OSS connect-apps/spec batch 27 Google Workspace CLI "
     "preset proven whole in Actions POC (sha256-pinned "
     "official binary, drive+gmail schema introspection, "
     "auth none 401 fail-closed, single exit gws_status, "
     "gws-check entry); not bundled, connect_apps sole "
     "connection/credential authority, community project "
     "not an officially supported Google product",
     "https://github.com/googleworkspace/cli",
     "connect-apps", "excluded"),
    ("msgspec", "0.23.0", "BSD-3-Clause",
     "pkg:pypi/msgspec@0.23.0",
     "OSS serialization/async-io batch 28 msgspec preset "
     "proven whole in Actions POC (Struct, json/msgpack "
     "Encoder/Decoder, convert, ValidationError, single "
     "exit msgspec_status, msgspec-check entry); queue "
     "class-3 duplicate loser not promoted, json_codec "
     "pydantic-core sole shipped JSON authority, not "
     "bundled as a direct dependency",
     "https://github.com/msgspec/msgspec",
     "serialization", "excluded"),
    ("aiofiles", "25.1.0", "Apache-2.0",
     "pkg:pypi/aiofiles@25.1.0",
     "OSS serialization/async-io batch 28 aiofiles preset "
     "proven whole in Actions POC (async open/iteration, "
     "ospath, tempfile, single exit aiofiles_status, "
     "aiofiles-check entry); queue class-2 async-io "
     "preset only, sync pathlib + atomic_write sole "
     "shipped file authority, transitive in uv.lock",
     "https://github.com/Tinche/aiofiles",
     "async-io", "excluded"),
    ("a2ui", "0.10.0", "Apache-2.0",
     "pkg:pypi/a2ui-core@0.10.0",
     "OSS agent-ui batch 29 a2ui preset proven whole in "
     "Actions POC (BasicCatalog v1.0, MessageProcessor "
     "surface lifecycle, INTEGRITY_ERROR, single exit "
     "a2ui_status, a2ui-check entry); queue class-2 "
     "preset only, locked workbench sole shipped UI "
     "authority, not bundled",
     "https://github.com/a2ui-project/a2ui",
     "agent-ui", "excluded"),
    ("ag-ui", "1.0.1", "MIT",
     "pkg:pypi/ag-ui-protocol@1.0.1",
     "OSS agent-ui batch 29 ag-ui preset proven whole in "
     "Actions POC (typed events, EventEncoder SSE, "
     "ValidationError, single exit ag_ui_status, "
     "ag-ui-check entry); queue class-2 preset only, "
     "event_value sole shipped event judgement "
     "authority, not bundled",
     "https://github.com/ag-ui-protocol/ag-ui",
     "agent-ui", "excluded"),
    ("assistant-ui", "0.16.4", "MIT",
     "pkg:npm/%40assistant-ui/react@0.16.4",
     "OSS chat-ui/log batch 30 assistant-ui preset proven "
     "whole in Actions POC (useLocalRuntime, Thread/Message/"
     "Composer primitives, append run, repository roundtrip, "
     "single exit assistant_ui_status, assistant-ui-check "
     "entry); queue class-2 preset only, locked workbench "
     "sole shipped UI authority, Assistant Cloud not taken, "
     "not bundled",
     "https://github.com/assistant-ui/assistant-ui",
     "chat-ui", "excluded"),
    ("anarlog", "2.0.22", "MIT",
     "pkg:github/fastrepl/anarlog@desktop_v2.0.22",
     "OSS chat-ui/log batch 30 anarlog preset proven whole "
     "in Actions POC (official CLI version/help/auth/"
     "capabilities, doctor fail-closed, MCP tools/list, "
     "single exit anarlog_status, anarlog-check entry); "
     "queue class-2 preset only, note_value sole meeting-"
     "capture judgement authority, enterprise/** commercial "
     "excluded, not bundled",
     "https://github.com/fastrepl/anarlog",
     "meeting-notes", "excluded"),
    ("astryx", "0.7.37", "MIT",
     "pkg:npm/%40astryxdesign/core@0.7.37",
     "OSS design-system/server batch 31 astryx preset "
     "proven whole in Actions POC (Theme neutral dark, "
     "Button/Badge/Card render, click run, CLI component "
     "list, single exit astryx_status, astryx-check "
     "entry); queue class-2 preset only, locked workbench "
     "sole shipped UI authority, render_value sole "
     "component judgement, lab/canary not taken, not "
     "bundled",
     "https://github.com/meta/astryx",
     "design-system", "excluded"),
    ("caddy", "2.11.9", "Apache-2.0",
     "pkg:github/caddyserver/caddy@v2.11.9",
     "OSS design-system/server batch 31 caddy preset "
     "proven whole in Actions POC (version, list-modules, "
     "adapt, validate, loopback respond + reverse_proxy, "
     "bad config fail-closed, single exit caddy_status, "
     "caddy-check entry); queue class-2 preset only, "
     "proxy_value sole HTTPS-exposure judgement, shipped "
     "gateway sole server authority, not bundled",
     "https://github.com/caddyserver/caddy",
     "https-server", "excluded"),
    ("caveman", "5.1.0", "Apache-2.0",
     "pkg:npm/%40caveman-ai/cli@5.1.0",
     "OSS skills/workflow batch 32 caveman preset "
     "proven whole in Actions POC (version, help, "
     "status, tools, setup --install checksum-verified "
     "binaries, toon round-trip, compress metering, "
     "single exit caveman_status, caveman-check "
     "entry); queue class-2 preset only, context_value "
     "sole compression-fidelity judgement, cloud not "
     "taken, not bundled",
     "https://github.com/JuliusBrussee/caveman",
     "context-compression", "excluded"),
    ("conductor", "2.1.0", "Apache-2.0",
     "pkg:pypi/conductor-python@2.1.0",
     "OSS skills/workflow batch 32 conductor preset "
     "proven whole offline in Actions POC (workflow "
     "builder SIMPLE+HUMAN, serialisation round-trip, "
     "TaskDef retry/timeout, execute fail-closed, "
     "single exit conductor_status, conductor-check "
     "entry); queue class-2 preset only, workflow_value "
     "sole resume judgement, shipped scheduler sole "
     "workflow authority, not bundled",
     "https://github.com/conductor-oss/conductor",
     "durable-workflow", "excluded"),
    ("excalidraw", "0.18.1", "MIT",
     "pkg:npm/%40excalidraw/excalidraw@0.18.1",
     "OSS whiteboard/geo batch 33 excalidraw preset "
     "proven whole in Actions POC (convert elements, "
     "serialize/restore round-trip, scene version, "
     "bounds, exportToSvg, single exit excalidraw_status, "
     "excalidraw-check entry); queue class-2 preset only, "
     "locked workbench sole UI authority, render_value "
     "sole design-component judgement, hosted "
     "collaboration not taken, not bundled",
     "https://github.com/excalidraw/excalidraw",
     "whiteboard", "excluded"),
    ("geopy", "2.5.0", "MIT",
     "pkg:pypi/geopy@2.5.0",
     "OSS whiteboard/geo batch 33 geopy preset proven "
     "whole offline in Actions POC (Point parse/format, "
     "geodesic + great_circle cross-checked vs shipped "
     "geo_distance, units, Location, Nominatim "
     "constructed no network, RateLimiter, bad "
     "coordinate fail-closed, single exit geopy_status, "
     "geopy-check entry); queue class-2 preset only, "
     "geo_distance sole geodesic authority, not bundled",
     "https://github.com/geopy/geopy",
     "geocoding", "excluded"),
    ("google/skills", "6b178b3d204f", "Apache-2.0",
     "pkg:github/google/skills@6b178b3d204f26def0ba36df99090e288b3ed469",
     "OSS skills/home batch 34 google/skills preset "
     "proven whole in Actions POC (pinned-commit fetch, "
     "index 243, 245 SKILL.md frontmatter name == "
     "directory, indexed files present, 9 plugin "
     "manifests, single exit google_skills_status, "
     "google-skills-check entry); queue class-2 preset "
     "only, skill_frontmatter sole frontmatter authority, "
     "no bulk cloud/ads import, not bundled",
     "https://github.com/google/skills",
     "agent-skills", "excluded"),
    ("homeassistant", "2026.12.4", "Apache-2.0",
     "pkg:pypi/homeassistant@2026.12.4",
     "OSS skills/home batch 34 home-assistant preset "
     "BLOCKED not installed (orjson==3.13.0 Critical "
     "CVE-2026-120506 no fixed release, run "
     "53302275160 grype red, hash lock withdrawn, "
     "single exit "
     "home_assistant_status, home-assistant-check "
     "entry); queue class-2 preset only, "
     "automation_value sole home automation admission "
     "authority, docs CC BY-NC-SA and cloud "
     "subscription not taken, not bundled",
     "https://github.com/home-assistant/core",
     "home-automation", "excluded"),
    ("last30days", "0de4243f9600", "MIT",
     "pkg:github/mvanhorn/last30days-skill@0de4243f96007bffd973bafda4424f7a43fe607f",
     "OSS research/map batch 35 last30days preset "
     "proven whole in Actions POC (pinned-commit fetch, "
     "216 skill files, 147 lib modules, 18 references, "
     "--mock research run offline schema 1.4 window 30 "
     "no browser cookies, single exit last30days_status, "
     "last30days-check entry); queue class-2 preset "
     "only, research_value sole recent-signal admission "
     "authority, no bulk import, not bundled",
     "https://github.com/mvanhorn/last30days-skill",
     "recent-research", "excluded"),
    ("leaflet", "1.9.4", "BSD-2-Clause",
     "pkg:npm/leaflet@1.9.4",
     "OSS research/map batch 35 leaflet preset proven "
     "whole in Actions POC (jsdom map setView/center/"
     "zoom, marker+popup, GeoJSON layers+bounds, "
     "latLngBounds, EPSG3857 project, distanceTo, tile "
     "URL template without fetching, single exit "
     "leaflet_status, leaflet-check entry); queue "
     "class-2 preset only, locked workbench sole UI "
     "authority, geojson_summary sole GeoJSON authority, "
     "OSM tile service not taken, not bundled",
     "https://github.com/Leaflet/Leaflet",
     "map", "excluded"),
    ("loguru", "0.8.0", "MIT",
     "pkg:pypi/loguru@0.8.0",
     "OSS log/diagram batch 36 loguru preset proven "
     "whole in Actions POC (hash-verified wheel, "
     "serialize JSON sink, bind extra, level filter, "
     "file rotation + retention, exception capture, "
     "single exit loguru_status, loguru-check entry); "
     "queue class-2 preset only, structlog sole "
     "structured-logging authority, log_value sole "
     "log-shape judgement, not bundled",
     "https://github.com/Delgan/loguru",
     "logging", "excluded"),
    ("mermaid", "13.0.0", "MIT",
     "pkg:npm/mermaid@13.0.0",
     "OSS log/diagram batch 36 mermaid preset proven "
     "whole in Actions POC (jsdom parse flowchart + "
     "sequence, detectType, render SVG, invalid parse "
     "rejects, single exit mermaid_status, "
     "mermaid-check entry); queue class-2 preset only, "
     "locked workbench sole UI authority, render_value "
     "sole design-component judgement, hosted Mermaid "
     "Chart not taken, not bundled",
     "https://github.com/mermaid-js/mermaid",
     "diagram", "excluded"),
    ("miniskydive", "0.2.1", "Apache-2.0",
     "pkg:github/MiG-NJU/MiniSkydive@d1420dc022ccee2074",
     "OSS agent/skill batch 37 miniskydive preset proven "
     "whole in Actions POC (pinned commit fetch, 306 files, "
     "36 src modules AST-compiled, official action parser "
     "parse-only, single exit miniskydive_status, "
     "miniskydive-check entry); queue class-2 preset only, "
     "screen_value sole frame-send judgement, approval gate "
     "sole execution authority, not bundled",
     "https://github.com/MiG-NJU/MiniSkydive",
     "desktop-agent", "excluded"),
    ("obsidian-skills", "1.2.4", "MIT",
     "pkg:github/obsidianmd/obsidian-skills@43d0e1faa2c671b07264",
     "OSS agent/skill batch 37 obsidian-skills preset proven "
     "whole in Actions POC (pinned commit fetch, 30 files, "
     "7 skills frontmatter, plugin/marketplace manifests, "
     "single exit obsidian_skills_status, "
     "obsidian-skills-check entry); queue class-2 preset "
     "only, note_value sole vault write admission, skill "
     "catalogue sole shipped skill authority, proprietary "
     "app and paid Sync/Publish not taken, not bundled",
     "https://github.com/obsidianmd/obsidian-skills",
     "skills", "excluded"),
    ("open-code-review", "1.15.7", "Apache-2.0",
     "pkg:github/alibaba/open-code-review@1781368811e4f3f99",
     "OSS review/agent batch 38 open-code-review preset "
     "proven whole in Actions POC (pinned commit fetch, "
     "1530 files, 658 Go files, official Node "
     "launcher/version tests, single exit "
     "open_code_review_status, open-code-review-check "
     "entry); queue class-2 preset only, agent_value "
     "judged_code_review_run sole review admission, "
     "approval gate sole outbound authority, not bundled",
     "https://github.com/alibaba/open-code-review",
     "code-review", "excluded"),
    ("pansalegrand", "0.7.3-dev.14", "Apache-2.0",
     "pkg:github/PansaLegrand/open-source-skydive@13652944c9f6f952f",
     "OSS review/agent batch 38 pansalegrand preset "
     "proven whole in Actions POC (pinned commit fetch, "
     "462 files, 220 Rust files, official Node "
     "gate/align tests 17 pass, single exit "
     "pansalegrand_status, pansalegrand-check entry); "
     "queue class-2 preset only, approval gate sole "
     "execution authority, screen_value/interrupt sole "
     "frame/interrupt judgement, not bundled",
     "https://github.com/PansaLegrand/open-source-skydive",
     "desktop-agent", "excluded"),
    ("pendulum", "3.3.0", "MIT",
     "pkg:pypi/pendulum@3.3.0",
     "OSS time/profile batch 39 pendulum preset "
     "proven whole in Actions POC (wheel sha256 "
     "pinned, timezone/UTC/ISO/duration/diff, single "
     "exit pendulum_status, pendulum-check entry); "
     "queue class-2 preset only, date_parse/iso_time "
     "sole date/ISO parsing authority, not bundled",
     "https://github.com/sdispater/pendulum",
     "datetime", "excluded"),
    ("pyinstrument", "5.1.4", "BSD-3-Clause",
     "pkg:pypi/pyinstrument@5.1.4",
     "OSS time/profile batch 39 pyinstrument preset "
     "proven whole in Actions POC (wheel sha256 "
     "pinned, Profiler busy function text+HTML "
     "reports, single exit pyinstrument_status, "
     "pyinstrument-check entry); queue class-2 preset "
     "only, shipped performance gates sole performance "
     "judgement, not bundled",
     "https://github.com/joerick/pyinstrument",
     "profiler", "excluded"),
    ("textual", "8.2.8", "MIT",
     "pkg:pypi/textual@8.2.8",
     "OSS tui/watch batch 40 textual preset "
     "proven whole in Actions POC (wheel sha256 "
     "pinned, headless App pilot click count/label, "
     "single exit textual_status, textual-check "
     "entry); queue class-2 preset only, shipped "
     "workbench sole UI authority and terminal_value "
     "sole terminal judgement, not bundled",
     "https://github.com/Textualize/textual",
     "tui", "excluded"),
    ("watchdog", "7.1.1", "Apache-2.0",
     "pkg:pypi/watchdog@7.1.1",
     "OSS tui/watch batch 40 watchdog preset "
     "proven whole in Actions POC (wheel sha256 "
     "pinned, PollingObserver created+modified "
     "events stop/join, single exit watchdog_status, "
     "watchdog-check entry); queue class-2 preset "
     "only, watch_value sole watchdog/monitor "
     "judgement, not bundled",
     "https://github.com/gorakhargosh/watchdog",
     "filesystem-watch", "excluded"),
    ("xmltodict", "1.1.1", "MIT",
     "pkg:pypi/xmltodict@1.1.1",
     "OSS xml/skill batch 41 xmltodict preset "
     "proven whole in Actions POC (wheel sha256 "
     "pinned, parse/unparse round-trip force_list "
     "malformed rejected, single exit "
     "xmltodict_status, xmltodict-check entry); "
     "queue class-2 preset only, xml_parse sole "
     "shipped XML parsing authority, not bundled",
     "https://github.com/martinblech/xmltodict",
     "xml-dict", "excluded"),
    ("stitch-skills", "1.0.0", "Apache-2.0",
     "pkg:github/google-labs-code/stitch-skills@"
     "5f0a59a4b58fd4e1eac60b95447bfb8005412902",
     "OSS xml/skill batch 41 stitch-skills preset "
     "proven whole in Actions POC (pinned commit, "
     "111 files 16 skills 3 plugin manifests, "
     "single exit stitch_skills_status, "
     "stitch-skills-check entry); queue class-2 "
     "preset only, hosted Stitch MCP/API key never "
     "taken, skill catalogue sole shipped skill "
     "authority, not bundled",
     "https://github.com/google-labs-code/stitch-skills",
     "design-skills", "excluded"),
    ("security-audit-skill", "ff8913ca", "MIT",
     "pkg:github/cloudflare/security-audit-skill@"
     "ff8913ca900023b4b50b7d0db54fb9c321d7d29f",
     "OSS audit/monitor batch 42 security-audit-skill "
     "preset proven whole in Actions POC (pinned "
     "commit, 637 files 85 skill files official "
     "validator tests 144 pass, single exit "
     "security_audit_skill_status, "
     "security-audit-skill-check entry); queue class-2 "
     "preset only, skill catalogue sole shipped skill "
     "authority, not bundled",
     "https://github.com/cloudflare/security-audit-skill",
     "security-audit-skill", "excluded"),
    ("uptime-kuma", "2.5.14", "MIT",
     "pkg:github/louislam/uptime-kuma@"
     "5cd15a390ba4d13e40f6d12a24ac7cc04fbaced0",
     "OSS audit/monitor batch 42 uptime-kuma preset "
     "proven whole in Actions POC (pinned commit, "
     "805 files 109 notification providers official "
     "monitor-conditions tests 21 pass, single exit "
     "uptime_kuma_status, uptime-kuma-check entry); "
     "queue class-2 preset only, monitor_value/"
     "health_value sole shipped monitor/health "
     "judgement authorities, not bundled",
     "https://github.com/louislam/uptime-kuma",
     "uptime-monitor", "excluded"),
    ("securesystemslib", "1.6.0", "MIT OR Apache-2.0",
     "pkg:pypi/securesystemslib@1.6.0",
     "Official signing backend for python-tuf [tuf] extra; "
     "not in default bundle",
     "https://github.com/secure-systems-lab/securesystemslib",
     "security", "optional"),
    ("context7-mcp", "4.9.22", "MIT",
     "pkg:npm/%40upstash/context7-mcp@4.9.22",
     "OSS batch 11 library-docs MCP preset exact pin "
     "(context7-check probe, tools-verify POC); hosted docs "
     "lookup owner-enabled only, not bundled",
     "https://github.com/upstash/context7",
     "mcp-preset", "excluded"),
)


def oss_face_components() -> list:
    """CycloneDX components for OSS face 4-10 replacements.

    Deterministic, same contract as :func:`dev_gate_components`;
    dual-license entries emit a CycloneDX license expression.
    """
    components = []
    for (name, version, license_id, purl, description, source,
         _category, scope) in OSS_FACE_COMPONENTS:
        if " OR " in license_id or " AND " in license_id:
            licenses = [{"expression": license_id}]
        else:
            licenses = [{"license": {"id": license_id}}]
        component = {
            "type": "library",
            "bom-ref": purl,
            "name": name,
            "version": version,
            "description": description,
        }
        if scope:
            component["scope"] = scope
        component["purl"] = purl
        component["licenses"] = licenses
        component["externalReferences"] = [
            {"type": "vcs", "url": source}]
        component["properties"] = [
            {"name": "liuhao:category", "value": "oss-face"}]
        components.append(component)
    return components


#: CI-only locked npm manifests (zizmor adhoc-packages remediation,
#: 20d5e9cf): workflows install these CLIs with ``npm ci`` from a
#: committed manifest+lock instead of an ad-hoc ``npm install -g``.
#: The merge gate demands NOTICE + SBOM + LICENSE-INVENTORY in the
#: same diff as any package.json change; before this coverage the
#: generator never read the manifests, so a regen was a zero diff
#: and the companions could not be produced (CI 53307939206).
CI_NPM_GLOB = "packaging/ci-npm-*"
CI_NPM_PROPERTIES = ("liuhao:ci-npm-manifest",
                     "liuhao:ci-npm-locked-packages")


def _npm_purl(name: str, version: str) -> str:
    """CycloneDX purl for an npm package, OSS_FACE table encoding."""
    if name.startswith("@"):
        scope, _, rest = name[1:].partition("/")
        return f"pkg:npm/%40{scope}/{rest}@{version}"
    return f"pkg:npm/{name}@{version}"


def ci_npm_direct_deps(root: Path = REPO_ROOT) -> list:
    """Direct deps of every ``packaging/ci-npm-*`` manifest.

    Each entry: manifest/lock repo-relative paths, npm name, exact
    pinned version, lock license, purl, and the lock's total
    package count (direct + transitive). Loud ``ValueError`` on a
    missing lock, a non-exact pin, a pin/lock version mismatch, or
    a lock entry without license/integrity — never a silent skip.
    """
    deps = []
    for manifest_dir in sorted(root.glob(CI_NPM_GLOB)):
        if not manifest_dir.is_dir():
            continue
        manifest_path = manifest_dir / "package.json"
        lock_path = manifest_dir / "package-lock.json"
        rel = manifest_dir.relative_to(root).as_posix()
        if not manifest_path.exists() or not lock_path.exists():
            raise ValueError(
                f"{rel}: ci-npm manifest needs package.json + "
                "package-lock.json")
        manifest = json.loads(manifest_path.read_text(
            encoding="utf-8"))
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        packages = lock.get("packages")
        if not isinstance(packages, dict) or "" not in packages:
            raise ValueError(f"{rel}: package-lock has no packages")
        declared = manifest.get("dependencies") or {}
        if not declared:
            raise ValueError(f"{rel}: package.json declares no deps")
        if (packages[""].get("dependencies") or {}) != declared:
            raise ValueError(
                f"{rel}: package.json deps drift from lock root")
        for name, pin in sorted(declared.items()):
            if not re.fullmatch(r"[0-9][0-9A-Za-z.+-]*", str(pin)):
                raise ValueError(
                    f"{rel}: {name} pin {pin!r} is not exact")
            entry = packages.get(f"node_modules/{name}") or {}
            if entry.get("version") != pin:
                raise ValueError(
                    f"{rel}: {name} lock version "
                    f"{entry.get('version')!r} != pin {pin!r}")
            if not entry.get("license") or not str(
                    entry.get("integrity") or "").startswith("sha512-"):
                raise ValueError(
                    f"{rel}: {name} lock entry lacks license/integrity")
            deps.append({
                "manifest": f"{rel}/package.json",
                "lock": f"{rel}/package-lock.json",
                "name": name,
                "version": pin,
                "license": entry["license"],
                "purl": _npm_purl(name, pin),
                "locked_packages": len(packages) - 1,
            })
    return deps


def append_ci_npm_provenance(path: Path,
                             root: Path = REPO_ROOT) -> None:
    """Stamp ci-npm lock provenance onto registered components.

    Deterministic and idempotent, same contract as
    :func:`append_oss_face_components`, except the components
    already exist (OSS face registration, scope ``excluded``):
    this step only replaces the ``liuhao:ci-npm-*`` properties.
    A direct dep with no component at its purl is unregistered
    and fails loudly instead of being silently dropped.
    """
    deps = ci_npm_direct_deps(root)
    data = json.loads(path.read_text(encoding="utf-8"))
    by_purl = {str(c.get("purl") or ""): c
               for c in data.get("components") or []}
    for dep in deps:
        component = by_purl.get(dep["purl"])
        if component is None:
            raise ValueError(
                f"ci-npm direct dep {dep['name']}@{dep['version']} "
                f"({dep['manifest']}) has no SBOM component at "
                f"{dep['purl']}; register it (OSS_FACE_COMPONENTS + "
                "oss-registry.yaml + NOTICE.md) in the same diff")
        properties = [p for p in component.get("properties") or []
                      if p.get("name") not in CI_NPM_PROPERTIES]
        properties.append({"name": "liuhao:ci-npm-manifest",
                           "value": dep["lock"]})
        properties.append({
            "name": "liuhao:ci-npm-locked-packages",
            "value": str(dep["locked_packages"])})
        component["properties"] = properties
    _write_sbom(path, data)


def oss_registry_category(category: str) -> dict:
    """``{name: (version, license)}`` for oss-registry entries in a category.

    The registry is the single registration ledger; this is a
    deliberately small line parser for its regular entry shape
    (``- name:`` followed by indented ``key: value`` lines) so the
    generator stays stdlib-only. A shape change fails loudly here
    (empty/mismatched result) instead of silently passing.
    """
    entries: dict = {}
    current: dict = {}

    def flush() -> None:
        if current.get("category") == category and current.get("name"):
            entries[current["name"]] = (
                current.get("version", ""), current.get("license", ""))

    for raw in OSS_REGISTRY.read_text(encoding="utf-8").splitlines():
        stripped = raw.strip()
        if stripped.startswith("- name:"):
            flush()
            current = {"name": stripped.split(":", 1)[1].strip()
                       .strip('"').strip("'")}
        elif current and ":" in stripped and raw.startswith("    "):
            key, _, value = stripped.partition(":")
            if key in ("version", "license", "category"):
                current[key] = value.strip().strip('"').strip("'")
    flush()
    return entries


def oss_registry_frontend() -> dict:
    return oss_registry_category("frontend")


#: requirements 组件许可证钉表（E2 跨环境一致）：cyclonedx-py 的
#: requirements 模式会从生成环境已装包的元数据给部分组件补
#: licenses——OpenTelemetry 族在装有 otel 的环境（Windows CI venv /
#: 本地集成 venv）生成带 Apache-2.0，在没装 otel 的环境再生即整族
#: 丢失，同一提交两处字节不一致。许可证以 oss-registry.yaml
#: observability 登记为准钉死，生成后确定性写入（已有同键覆盖保
#: 键序、缺失追加于末尾，与 cyclonedx 补入位置一致），verify
#: 逐项核对钉表与登记、SBOM 三方一致。
REQUIREMENTS_LICENSE_PINS = {
    "opentelemetry-api": "Apache-2.0",
    "opentelemetry-exporter-http-transport": "Apache-2.0",
    "opentelemetry-exporter-otlp": "Apache-2.0",
    "opentelemetry-exporter-otlp-common": "Apache-2.0",
    "opentelemetry-exporter-otlp-proto-common": "Apache-2.0",
    "opentelemetry-exporter-otlp-proto-grpc": "Apache-2.0",
    "opentelemetry-exporter-otlp-proto-http": "Apache-2.0",
    "opentelemetry-instrumentation": "Apache-2.0",
    "opentelemetry-instrumentation-asgi": "Apache-2.0",
    "opentelemetry-instrumentation-fastapi": "Apache-2.0",
    "opentelemetry-proto": "Apache-2.0",
    "opentelemetry-sdk": "Apache-2.0",
    "opentelemetry-semantic-conventions": "Apache-2.0",
    "opentelemetry-util-http": "Apache-2.0",
}


def pin_requirements_licenses(path: Path) -> None:
    """Deterministically write pinned licenses (see table above)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    for component in data.get("components") or []:
        license_id = REQUIREMENTS_LICENSE_PINS.get(
            str(component.get("name") or ""))
        if license_id:
            component["licenses"] = [{"license": {"id": license_id}}]
    _write_sbom(path, data)


def dual_engine_components() -> list:
    """CycloneDX components from the dual-engine registration.

    Source of truth: ``compliance/DUAL-ENGINE-SBOM.json`` (status must
    be ``bundled``) cross-checked against the pinned versions in
    ``packaging/dual-engine-manifest.json`` -- the registration, the
    manifest pin, and the root SBOM can never silently drift apart.
    Components whose ``sbom_action`` is ``already_registered_native``
    (CPython) are skipped here because ``NATIVE_COMPONENTS`` already
    registers them; appending them again would duplicate the union.
    """
    registration = json.loads(DUAL_ENGINE_SBOM.read_text(encoding="utf-8"))
    if registration.get("status") != "bundled":
        raise ValueError(
            "compliance/DUAL-ENGINE-SBOM.json status must be 'bundled', "
            f"got {registration.get('status')!r}")
    manifest = json.loads(DUAL_ENGINE_MANIFEST.read_text(encoding="utf-8"))
    pins = {
        "node": str((manifest.get("node") or {}).get("version") or ""),
        "jarvis-node-sidecar": str(
            (manifest.get("sidecar") or {}).get("version") or ""),
        "cpython": str((manifest.get("python") or {}).get("version") or ""),
    }
    components = []
    seen: set = set()
    for entry in registration.get("components") or []:
        name = str(entry.get("sbom_component_name") or "")
        action = str(entry.get("sbom_action") or "")
        version = str(entry.get("version") or "")
        if not name or not version:
            raise ValueError(f"dual-engine component lacks name/version: {entry!r}")
        if name in seen:
            raise ValueError(f"duplicate dual-engine component: {name}")
        seen.add(name)
        pin = pins.get(str(entry.get("name") or ""))
        if pin is not None and pin != version:
            raise ValueError(
                f"dual-engine {entry.get('name')} version {version} != "
                f"manifest pin {pin}")
        if action == "already_registered_native":
            continue
        if action != "append":
            raise ValueError(f"dual-engine {name}: unknown sbom_action {action!r}")
        for upstream_path in entry.get("paths") or []:
            posix = str(upstream_path).replace("\\", "/")
            if (posix.startswith("enterprise/") or "/enterprise/" in posix
                    or PurePosixPath(posix).name.startswith("license-")):
                raise ValueError(
                    f"dual-engine {name}: forbidden upstream path {posix!r}")
        license_id = str(entry.get("license") or "").split(" ", 1)[0]
        purl = f"pkg:generic/jarvis-dual-engine-{name.replace('/', '-')}@{version}"
        properties = [
            {"name": "liuhao:registration",
             "value": "compliance/DUAL-ENGINE-SBOM.json"},
            {"name": "liuhao:dual-engine-type",
             "value": str(entry.get("type") or "")},
        ]
        for key, prop in (("ported_into", "liuhao:ported-into"),
                          ("payload_path", "liuhao:payload-path"),
                          ("pinned_in", "liuhao:pinned-in"),
                          ("compatibility", "liuhao:compatibility")):
            if entry.get(key):
                properties.append({"name": prop, "value": str(entry[key])})
        component = {
            "type": "framework" if name == "node" else "library",
            "bom-ref": purl,
            "name": name,
            "version": version,
            "description": (
                f"Dual-engine component registered in "
                f"compliance/DUAL-ENGINE-SBOM.json ({entry.get('type')}); "
                f"bundled via packaging/dual-engine-manifest.json"
            ),
            "purl": purl,
            "properties": properties,
        }
        # First-party sidecar carries the product license (repo LICENSE),
        # not a third-party SPDX id -- same calibre as the root component.
        if license_id and license_id != "Proprietary":
            component["licenses"] = [{"license": {"id": license_id}}]
        if entry.get("source"):
            component["externalReferences"] = [
                {"type": "distribution", "url": str(entry["source"])}]
        # Official runtime hashes (Node): registered in the dual-engine
        # SBOM from the upstream SHASUMS256.txt, emitted as CycloneDX
        # hashes so the root SBOM carries the supply-chain pin.
        official = entry.get("official_sha256") or {}
        if official:
            component["hashes"] = [
                {"alg": "SHA-256", "content": str(official[key])}
                for key in sorted(official)
            ]
            for key in sorted(official):
                properties.append({
                    "name": f"liuhao:official-sha256:{key}",
                    "value": str(official[key]),
                })
        # Official LICENSE full-text hash (eleventh C): registered
        # beside the runtime hashes so the root SBOM carries the
        # same license pin the staging/post-assembly gates enforce.
        if entry.get("license_sha256"):
            properties.append({
                "name": "liuhao:license-sha256",
                "value": str(entry["license_sha256"]),
            })
        components.append(component)
    return components


def _norm(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def parse_requirements(path: Path) -> dict:
    """Pinned ``name==version`` lines; anything else fail-closed.

    Unpinned, direct-URL and option lines used to be silently
    dropped, so drift checks compared a smaller lock than the one
    pip would install (sbom-check-b).  Only comments, pins and
    ``--hash=`` continuations are judgeable here.
    """
    out: dict = {}
    text = path.read_text(encoding="utf-8")
    if len(text) > 4_000_000:
        raise ValueError(f"{path}: requirements too large")
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") \
                or line.startswith("--hash="):
            continue
        if "==" not in line:
            raise ValueError(f"{path}: unpinned or option line")
        name, version = line.split("==", 1)
        # Hashed lock lines end with a continuation backslash
        # (``name==ver \`` + ``--hash=...`` lines); markers follow
        # ``;``. The version is the first whitespace token either way.
        tokens = version.split(";", 1)[0].strip().split()
        if not tokens or not tokens[0].rstrip("\\"):
            raise ValueError(f"{path}: pin without version")
        version = tokens[0].rstrip("\\")
        if any(tok != "\\" and not tok.startswith("--hash=")
               for tok in tokens[1:]):
            raise ValueError(f"{path}: inline option on pin line")
        if not re.fullmatch(r"[A-Za-z0-9_.\-]+", name.strip()) \
                or judged_sbom_text(name.strip()) is None \
                or version.startswith("=") or "*" in version \
                or judged_sbom_text(version) is None:
            raise ValueError(f"{path}: unjudgeable pin")
        key = _norm(name)
        if key in out:
            raise ValueError(f"{path}: duplicate pin {key}")
        out[key] = version
    if not out:
        raise ValueError(f"{path}: no pins")
    return out


def parse_uv_lock(path: Path) -> dict:
    """``[[package]]`` blocks of uv.lock (name + version only)."""
    out: dict = {}
    text = path.read_text(encoding="utf-8")
    if len(text) > 16_000_000:
        raise ValueError(f"{path}: uv.lock too large")
    for block in re.split(r"\[\[package\]\]", text)[1:]:
        name = re.search(r'name = "([^"]+)"', block)
        version = re.search(r'version = "([^"]+)"', block)
        if name and version:
            if judged_sbom_text(name.group(1)) is None \
                    or judged_sbom_text(version.group(1)) is None:
                raise ValueError(f"{path}: unjudgeable uv.lock entry")
            key = _norm(name.group(1))
            # Conflicting extras (dev vs speckit typer) legitimately
            # lock two versions of one package; keep every version.
            out.setdefault(key, set()).add(version.group(1))
    return out


def _strict_json(text: str):
    def no_dupes(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("duplicate JSON key")
            obj[key] = value
        return obj
    return json.loads(text, object_pairs_hook=no_dupes,
                      parse_constant=lambda c: (_ for _ in ()).throw(
                          ValueError("non-finite JSON constant")))


def sbom_components(path: Path) -> dict:
    """``{name: version}`` from a CycloneDX JSON SBOM."""
    text = path.read_text(encoding="utf-8")
    if len(text) > 16_000_000:
        raise ValueError(f"{path}: SBOM too large")
    try:
        data = _strict_json(text)
    except ValueError as exc:
        raise ValueError(f"{path}: unjudgeable SBOM JSON") from exc
    if type(data) is not dict or data.get("bomFormat") != "CycloneDX" \
            or type(data.get("components")) is not list \
            or not data["components"] \
            or len(data["components"]) > 100_000:
        raise ValueError(f"{path}: not a CycloneDX SBOM")
    out: dict = {}
    for component in data["components"]:
        if type(component) is not dict \
                or judged_sbom_text(component.get("name")) is None \
                or judged_sbom_text(component.get("version")) is None:
            raise ValueError(f"{path}: malformed SBOM component")
        key = _norm(component["name"])
        if key in out:
            raise ValueError(f"{path}: duplicate SBOM component {key}")
        out[key] = component["version"].strip()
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
    data["components"] = components
    _write_sbom(path, data)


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
    data["components"] = components
    _write_sbom(path, data)


def append_dual_engine_components(path: Path) -> None:
    """Append the dual-engine components cyclonedx-py cannot see.

    Deterministic and idempotent, same contract as
    :func:`append_native_components`: existing dual-engine entries are
    replaced from the registration, never duplicated.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    dual = dual_engine_components()
    dual_names = {c["name"] for c in dual}
    components = [
        c for c in data.get("components") or []
        if str(c.get("name") or "") not in dual_names
    ]
    components.extend(dual)
    data["components"] = components
    _write_sbom(path, data)


def append_frontend_components(path: Path) -> None:
    """Append the frontend npm components cyclonedx-py cannot see.

    Deterministic and idempotent, same contract as
    :func:`append_native_components`: existing frontend entries are
    replaced from ``FRONTEND_COMPONENTS``, never duplicated.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    frontend = frontend_components()
    frontend_names = {c["name"] for c in frontend}
    components = [
        c for c in data.get("components") or []
        if str(c.get("name") or "") not in frontend_names
    ]
    components.extend(frontend)
    data["components"] = components
    _write_sbom(path, data)


def append_dev_gate_components(path: Path) -> None:
    """Append the dev-extra merge-gate tools cyclonedx-py cannot see.

    Deterministic and idempotent, same contract as
    :func:`append_frontend_components`: existing dev-gate entries are
    replaced from ``DEV_GATE_COMPONENTS``, never duplicated.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    dev_gate = dev_gate_components()
    dev_gate_names = {c["name"] for c in dev_gate}
    components = [
        c for c in data.get("components") or []
        if str(c.get("name") or "") not in dev_gate_names
    ]
    components.extend(dev_gate)
    data["components"] = components
    _write_sbom(path, data)


def append_trimmed_components(path: Path) -> None:
    """Append the trimmed bundled engines cyclonedx-py cannot see.

    Deterministic and idempotent, same contract as
    :func:`append_dev_gate_components`: existing trimmed entries are
    replaced from ``TRIMMED_COMPONENTS``, never duplicated.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    trimmed = trimmed_components()
    trimmed_names = {c["name"] for c in trimmed}
    components = [
        c for c in data.get("components") or []
        if str(c.get("name") or "") not in trimmed_names
    ]
    components.extend(trimmed)
    data["components"] = components
    _write_sbom(path, data)


def append_oss_face_components(path: Path) -> None:
    """Append OSS face 4-10 components cyclonedx-py cannot see.

    Deterministic and idempotent, same contract as
    :func:`append_frontend_components`.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    face = oss_face_components()
    face_names = {c["name"] for c in face}
    components = [
        c for c in data.get("components") or []
        if str(c.get("name") or "") not in face_names
    ]
    components.extend(face)
    data["components"] = components
    _write_sbom(path, data)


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
    completed = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if completed.returncode != 0:
        print(completed.stdout, file=sys.stderr)
        print(completed.stderr, file=sys.stderr)
        raise SystemExit(f"cyclonedx-py failed (exit {completed.returncode})")
    if completed.stderr.strip():
        print(completed.stderr.strip(), file=sys.stderr)
    append_native_components(output)
    append_ported_components(output)
    append_dual_engine_components(output)
    append_frontend_components(output)
    append_dev_gate_components(output)
    append_trimmed_components(output)
    append_oss_face_components(output)
    append_ci_npm_provenance(output)
    pin_requirements_licenses(output)


def verify(sbom_path: Path) -> int:
    """Verify SBOM vs requirements.txt (fatal) and vs uv.lock (reported)."""
    try:
        sbom = sbom_components(sbom_path)
    except (OSError, ValueError) as exc:
        # Duplicate/malformed components are a verification
        # failure (rc 1), not a crash (ci28).
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    raw = json.loads(sbom_path.read_text(encoding="utf-8"))
    raw_names = [str(c.get("name") or "")
                 for c in raw.get("components") or []]
    duplicate_names = sorted(
        {name for name in raw_names if raw_names.count(name) > 1})
    req = parse_requirements(REQUIREMENTS)
    native = {name: version for name, version, *_ in NATIVE_COMPONENTS}
    # sbom_components() keys are _norm()-ed (``_`` -> ``-``); match that.
    ported = {_norm(c["name"]): c["version"] for c in ported_components()}
    dual = {_norm(c["name"]): c["version"]
            for c in dual_engine_components()}
    frontend = {_norm(c["name"]): c["version"]
                for c in frontend_components()}
    dev_gate = {_norm(c["name"]): c["version"]
                for c in dev_gate_components()}
    trimmed = {_norm(c["name"]): c["version"]
               for c in trimmed_components()}
    face = {_norm(c["name"]): c["version"]
            for c in oss_face_components()}
    errors: list = []
    if duplicate_names:
        errors.append(f"duplicate SBOM component names: {duplicate_names}")
    dual_missing = sorted(set(dual) - set(sbom))
    dual_diff = sorted(
        (name, dual[name], sbom[name])
        for name in set(dual) & set(sbom)
        if dual[name] != sbom[name]
    )
    if dual_missing:
        errors.append(
            f"dual-engine components missing from SBOM: {dual_missing}")
    if dual_diff:
        errors.append(
            f"dual-engine component version mismatch: {dual_diff}")
    overlap = sorted(set(dual) & (set(req) | set(native) | set(ported)))
    if overlap:
        errors.append(
            f"dual-engine components duplicate other registrations: {overlap}")
    frontend_missing = sorted(set(frontend) - set(sbom))
    frontend_diff = sorted(
        (name, frontend[name], sbom[name])
        for name in set(frontend) & set(sbom)
        if frontend[name] != sbom[name]
    )
    if frontend_missing:
        errors.append(
            f"frontend components missing from SBOM: {frontend_missing}")
    if frontend_diff:
        errors.append(
            f"frontend component version mismatch: {frontend_diff}")
    frontend_overlap = sorted(
        set(frontend) & (set(req) | set(native) | set(ported) | set(dual)))
    if frontend_overlap:
        errors.append(
            "frontend components duplicate other registrations: "
            f"{frontend_overlap}")
    # Single-ledger cross-check: every frontend table entry must be
    # registered in oss-registry.yaml as category frontend with the
    # same version + license; drift in either place fails verify.
    registry_frontend = oss_registry_frontend()
    registry_drift = sorted(
        (name, version, license_id, registry_frontend.get(name))
        for name, version, license_id, *_ in FRONTEND_COMPONENTS
        if registry_frontend.get(name) != (version, license_id)
    )
    if registry_drift:
        errors.append(
            "frontend components drift from oss-registry.yaml "
            "(name, table version, table license, registry "
            f"(version, license)): {registry_drift}")
    dev_gate_missing = sorted(set(dev_gate) - set(sbom))
    dev_gate_diff = sorted(
        (name, dev_gate[name], sbom[name])
        for name in set(dev_gate) & set(sbom)
        if dev_gate[name] != sbom[name]
    )
    if dev_gate_missing:
        errors.append(
            f"dev-gate components missing from SBOM: {dev_gate_missing}")
    if dev_gate_diff:
        errors.append(
            f"dev-gate component version mismatch: {dev_gate_diff}")
    dev_gate_overlap = sorted(
        set(dev_gate) & (set(req) | set(native) | set(ported)
                         | set(dual) | set(frontend)))
    if dev_gate_overlap:
        errors.append(
            "dev-gate components duplicate other registrations: "
            f"{dev_gate_overlap}")
    # Single-ledger cross-check: dev-gate table entries must be
    # registered in oss-registry.yaml as category security with the
    # same version + license.
    registry_security = oss_registry_category("security")
    dev_gate_registry_drift = sorted(
        (name, version, license_id, registry_security.get(name))
        for name, version, license_id, *_ in DEV_GATE_COMPONENTS
        if registry_security.get(name) != (version, license_id)
    )
    if dev_gate_registry_drift:
        errors.append(
            "dev-gate components drift from oss-registry.yaml "
            "(name, table version, table license, registry "
            f"(version, license)): {dev_gate_registry_drift}")
    trimmed_missing = sorted(set(trimmed) - set(sbom))
    trimmed_diff = sorted(
        (name, trimmed[name], sbom[name])
        for name in set(trimmed) & set(sbom)
        if trimmed[name] != sbom[name]
    )
    if trimmed_missing:
        errors.append(
            f"trimmed components missing from SBOM: {trimmed_missing}")
    if trimmed_diff:
        errors.append(
            f"trimmed component version mismatch: {trimmed_diff}")
    trimmed_overlap = sorted(
        set(trimmed) & (set(req) | set(native) | set(ported)
                        | set(dual) | set(frontend) | set(dev_gate)))
    if trimmed_overlap:
        errors.append(
            "trimmed components duplicate other registrations: "
            f"{trimmed_overlap}")
    # Single-ledger cross-check: trimmed table entries must be
    # registered in oss-registry.yaml as category
    # context-compression with the same version + license.
    registry_trimmed = oss_registry_category("context-compression")
    trimmed_registry_drift = sorted(
        (name, version, license_id, registry_trimmed.get(name))
        for name, version, license_id, *_ in TRIMMED_COMPONENTS
        if registry_trimmed.get(name) != (version, license_id)
    )
    if trimmed_registry_drift:
        errors.append(
            "trimmed components drift from oss-registry.yaml "
            "(name, table version, table license, registry "
            f"(version, license)): {trimmed_registry_drift}")
    face_missing = sorted(set(face) - set(sbom))
    face_diff = sorted(
        (name, face[name], sbom[name])
        for name in set(face) & set(sbom)
        if face[name] != sbom[name]
    )
    if face_missing:
        errors.append(
            f"OSS face components missing from SBOM: {face_missing}")
    if face_diff:
        errors.append(
            f"OSS face component version mismatch: {face_diff}")
    face_overlap = sorted(
        set(face) & (set(req) | set(native) | set(ported)
                     | set(dual) | set(frontend) | set(dev_gate)
                     | set(trimmed)))
    if face_overlap:
        errors.append(
            "OSS face components duplicate other registrations: "
            f"{face_overlap}")
    # Single-ledger cross-check: every face table entry must be
    # registered in oss-registry.yaml under its declared category
    # with the same version + license.
    face_registry_drift = []
    for (name, version, license_id, _purl, _desc, _source,
         category, _scope) in OSS_FACE_COMPONENTS:
        registered = oss_registry_category(category).get(name)
        if registered != (version, license_id):
            face_registry_drift.append(
                (name, category, version, license_id, registered))
    if face_registry_drift:
        errors.append(
            "OSS face components drift from oss-registry.yaml "
            "(name, category, table version, table license, "
            f"registry (version, license)): {face_registry_drift}")
    # ci-npm manifests: every direct dep must be a registered
    # component at its purl with matching version + lock license
    # and current lock provenance; a manifest-only change (the
    # 20d5e9cf merge-gate red) fails here until companions regen.
    try:
        ci_npm = ci_npm_direct_deps()
    except (OSError, ValueError) as exc:
        ci_npm = []
        errors.append(f"ci-npm manifests unjudgeable: {exc}")
    raw_by_purl = {str(c.get("purl") or ""): c
                   for c in raw.get("components") or []}
    for dep in ci_npm:
        component = raw_by_purl.get(dep["purl"])
        if component is None:
            errors.append(
                f"ci-npm direct dep {dep['name']}@{dep['version']} "
                f"({dep['manifest']}) missing from SBOM")
            continue
        if " OR " in dep["license"] or " AND " in dep["license"]:
            expected_licenses = [{"expression": dep["license"]}]
        else:
            expected_licenses = [{"license": {"id": dep["license"]}}]
        properties = {p.get("name"): p.get("value")
                      for p in component.get("properties") or []}
        if component.get("version") != dep["version"] \
                or component.get("scope") != "excluded" \
                or component.get("licenses") != expected_licenses \
                or properties.get("liuhao:ci-npm-manifest") \
                != dep["lock"] \
                or properties.get("liuhao:ci-npm-locked-packages") \
                != str(dep["locked_packages"]):
            errors.append(
                f"ci-npm component drift for {dep['name']}: SBOM "
                "version/scope/licenses/provenance != manifest+lock "
                f"({dep['lock']}); regen companions")
    missing = sorted(set(req) - set(sbom))
    extra = sorted(set(sbom) - set(req) - set(native) - set(ported)
                   - set(dual) - set(frontend) - set(dev_gate)
                   - set(trimmed) - set(face))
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
    # Full-component compare for ported entries (E2): name/version
    # alone let a stale SBOM pass verify-only while the Windows
    # byte-compare job failed -- rakazo/openmausbot gained
    # NOTICE.txt, so fresh generation carries liuhao:notice-file
    # on their 16 modules and the committed SBOM did not. Any
    # property drift (notice/license file, wiring, paths) is fatal
    # here too, on every platform.
    raw_by_name = {str(c.get("name") or ""): c
                   for c in raw.get("components") or []}
    ported_full_diff = sorted(
        c["name"] for c in ported_components()
        if _canonicalize(raw_by_name.get(c["name"]))
        != _canonicalize(c))
    if ported_full_diff:
        errors.append(
            "ported upstream components differ from registration "
            f"(full compare): {ported_full_diff}")
    # Pinned requirements licenses (E2): SBOM, pin table, and the
    # oss-registry observability registration must agree, so an
    # ambient-environment regeneration cannot silently drop them.
    registry_observability = oss_registry_category("observability")
    license_pin_diff = sorted(
        name for name, license_id in REQUIREMENTS_LICENSE_PINS.items()
        if (raw_by_name.get(name) or {}).get("licenses")
        != [{"license": {"id": license_id}}]
        or registry_observability.get(name, ("", ""))[1] != license_id
        or _norm(name) not in req)
    if license_pin_diff:
        errors.append(
            "pinned requirements licenses drift (SBOM / pin table / "
            f"oss-registry / requirements.txt): {license_pin_diff}")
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
          f"ported upstream components: {len(ported)}; "
          f"dual-engine components: {len(dual)}; "
          f"frontend components: {len(frontend)}; "
          f"dev-gate components: {len(dev_gate)}; "
          f"trimmed components: {len(trimmed)}; "
          f"OSS face components: {len(face)}; "
          f"ci-npm direct deps: {len(ci_npm)}")
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("SBOM matches requirements.txt + native + ported upstream + "
          "dual-engine + frontend + dev-gate + trimmed + OSS face "
          "components exactly (names + versions, no duplicates); "
          "ci-npm manifest direct deps carry lock provenance.")
    # Cross-check vs uv.lock: shared-package version drift reported;
    if UV_LOCK.exists():
        lock = parse_uv_lock(UV_LOCK)
        lock_missing = sorted(set(lock) - set(sbom) - set(native) - set(dual))
        lock_diff = sorted(
            (name, sorted(lock[name]), sbom[name])
            for name in set(lock) & set(sbom)
            if sbom[name] not in lock[name]
        )
        print(f"uv.lock packages: {len(lock)} "
              f"({len(lock_missing)} extras/dev/transitive only in lock, "
              "expected outside the runtime SBOM)")
        if lock_diff:
            print(
                "WARNING: uv.lock version drift vs the SBOM "
                f"({len(lock_diff)} version diffs) — align pyproject caps, "
                "uv.lock, requirements.txt and the SBOM in one round.",
                file=sys.stderr,
            )
            print(f"  version diffs (name, uv.lock, SBOM): {lock_diff}",
                  file=sys.stderr)
        else:
            print("uv.lock agrees with the SBOM on shared packages.")
    return 0


def _first_diff(committed: bytes, fresh: bytes) -> str:
    """One-line diagnostic for a byte mismatch (offset/line/context).

    The comparison stays a strict byte comparison; this only makes a
    CI failure self-explaining instead of a bare "differs".
    """
    limit = min(len(committed), len(fresh))
    offset = next((i for i in range(limit) if committed[i] != fresh[i]),
                  limit)
    line = committed[:offset].count(b"\n") + 1
    context = 60
    crlf = b"\r\n"
    return (
        f"first difference at byte {offset} (line {line}); "
        f"committed {len(committed)} bytes / "
        f"{committed.count(crlf)} CRLF, "
        f"fresh {len(fresh)} bytes / {fresh.count(crlf)} CRLF; "
        f"committed context {committed[offset:offset + context]!r}, "
        f"fresh context {fresh[offset:offset + context]!r}"
    )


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
                    "generation; run scripts/generate_sbom.py to regenerate. "
                    + _first_diff(committed, fresh),
                    file=sys.stderr,
                )
                return 1
            print(f"SBOM {args.output} matches a fresh generation.")
            return verify(args.output)
    generate(args.output)
    return verify(args.output)


if __name__ == "__main__":
    raise SystemExit(main())
