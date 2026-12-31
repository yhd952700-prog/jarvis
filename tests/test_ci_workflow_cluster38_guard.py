"""Workflow cluster38 guard: CodeQL language coverage.

codeql.yml's matrix held only python + javascript-typescript while
the tree ships Go (go-engine + sdk/go), Java, C#, Ruby and Rust SDKs
plus 18 workflow files -- none of that code ever got a CodeQL
database, so the non-blocking baseline silently covered two of the
shipped languages. The widened matrix carries a per-language
build-mode because build-mode none is unsupported for Go (manual
build of both modules) and extracts Java only under java-kotlin.

Still uncovered and recorded in the workflow header, not hidden:
Kotlin (needs a Gradle build, sdk/kotlin has no wrapper), Swift
(macOS runner, outside the pinned labels), PHP (no CodeQL
extractor). This guard pins the covered set, the build modes, the
Go manual-build steps, and the uncovered note, so a language cannot
be dropped -- or added with a build mode CodeQL rejects -- silently.
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CODEQL = ROOT / ".github" / "workflows" / "codeql.yml"

# language -> (build-mode, shipped source marker that must exist)
EXPECTED = {
    "actions": ("none", ".github/workflows/ci.yml"),
    "python": ("none", "main.py"),
    "javascript-typescript": ("none", "frontend/package.json"),
    "ruby": ("none", "sdk/ruby/jarvis-sdk/lib/jarvis/sdk.rb"),
    "csharp": ("none", "sdk/csharp/jarvis-sdk/src/JarvisClient.cs"),
    "java-kotlin": (
        "none",
        "sdk/java/jarvis-sdk/src/main/java/com/jarvis/sdk/JarvisClient.java",
    ),
    "rust": ("none", "sdk/rust/jarvis-sdk/src/lib.rs"),
    "go": ("manual", "go-engine/main.go"),
}


def _workflow() -> dict:
    data = yaml.safe_load(CODEQL.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def test_codeql_matrix_covers_shipped_languages_with_valid_build_modes():
    job = _workflow()["jobs"]["analyze"]
    include = job["strategy"]["matrix"]["include"]
    assert len(include) >= len(EXPECTED), "matrix shrank; do not drop a language"
    modes = {entry["language"]: entry["build-mode"] for entry in include}
    assert modes == {lang: mode for lang, (mode, _) in EXPECTED.items()}
    for language, (_, marker) in EXPECTED.items():
        assert (ROOT / marker).exists(), (
            f"CodeQL language {language} has no shipped source at {marker}")
    # Non-blocking baseline until triaged: widening coverage must not
    # silently turn this into a gate, or drop the timeout.
    assert job.get("continue-on-error") is True
    assert job.get("timeout-minutes")
    steps = job.get("steps") or []
    init = next(s for s in steps if "codeql-action/init@" in str(s.get("uses")))
    # Per-language mode from the matrix, never a hardcoded none (Go
    # has no none mode; hardcoding it breaks the go leg).
    assert init["with"]["build-mode"] == "${{ matrix.build-mode }}"
    assert init["with"]["languages"] == "${{ matrix.language }}"


def test_codeql_go_manual_build_and_uncovered_note():
    text = CODEQL.read_text(encoding="utf-8")
    job = _workflow()["jobs"]["analyze"]
    steps = job.get("steps") or []
    setup_go = [s for s in steps if "actions/setup-go@" in str(s.get("uses"))]
    assert len(setup_go) == 1
    assert setup_go[0].get("if") == "matrix.language == 'go'"
    assert "@d8cbb8045d7f43706b9177cceb36c1f91a6644d5" in setup_go[0]["uses"]
    builds = [s for s in steps
              if s.get("if") == "matrix.language == 'go'" and s.get("run")]
    assert len(builds) == 1
    assert "go-engine" in builds[0]["run"]
    assert "sdk/go/jarvis" in builds[0]["run"]
    # Uncovered languages stay recorded with reasons, not silently
    # absent (same rule as the supply-chain-audit tail note).
    for name in ("Kotlin", "Swift", "PHP"):
        assert name in text, f"uncovered language {name} lost its note"
