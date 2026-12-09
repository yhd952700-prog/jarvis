"""Tests for the general-search skill (Jarvis v1.1, roadmap 218).

Two honest layers on this Linux dev VM (the skill runtime executes
scripts only on Windows, skill_runtime.py non-Windows _launch raises):
1. Package layer: skill_packages.inspect_path (parse + registry).
2. Script layer: the entrypoint script executed with the exact runner
   command build_command() produces (python -I -X utf8 -c _PY_RUNNER),
   stdin/stdout contract identical to the Windows side.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

PACKAGE = "general-search"
ENTRYPOINT = "search"
SCRIPT = "scripts/search.py"

# ---------------------------------------------------------------------- #
# Fixtures (deterministic, invented only as test data)
# ---------------------------------------------------------------------- #

SEARCH_FIXTURE = {
    "query": "  Solar   Panel Efficiency ",
    "candidates": [
        {"title": "Solar Panel Efficiency Guide",
         "url": "https://example.com/solar-guide",
         "snippet": "How to improve solar panel efficiency at home",
         "source": "Example Blog", "published": "2026-01-10"},
        {"title": "Solar Panel Installation",
         "url": "https://example.com/install",
         "snippet": "panel mounting tips",
         "source": "Example Blog", "published": "2026-02-01"},
        # Duplicate of the first URL (case + trailing slash differ).
        {"title": "Home Solar Basics",
         "url": "HTTPS://EXAMPLE.COM/solar-guide/",
         "snippet": "solar energy basics",
         "source": "Example Blog", "published": "2026-03-01"},
        {"title": "Battery Storage",
         "url": "https://example.com/battery",
         "snippet": "store solar energy",
         "source": "Example Blog", "published": "2025-12-01"},
        # Same hit count as Installation, but undated -> sorts after it.
        {"title": "Solar Panel Maintenance",
         "url": "https://example.com/maint",
         "snippet": "cleaning your panel",
         "source": "Example Blog"},
        {"title": "Wind Turbine Guide",
         "url": "https://example.com/wind",
         "snippet": "wind energy",
         "source": "Example Blog", "published": "2026-05-01"},
    ],
}

DATE_FIXTURE = {
    "query": "solar",
    "candidates": [
        {"title": "Solar A", "url": "https://example.com/a",
         "snippet": "solar", "source": "S", "published": "2026-01-01"},
        {"title": "Solar B", "url": "https://example.com/b",
         "snippet": "solar", "source": "S", "published": "2026-03-01"},
        {"title": "Solar C", "url": "https://example.com/c",
         "snippet": "solar", "source": "S"},
    ],
}


# ---------------------------------------------------------------------- #
# Helpers (same pattern as tests/test_trade_skills.py)
# ---------------------------------------------------------------------- #

def _inspect(package_name):
    from src.gateway.skill_packages import inspect_path

    return inspect_path(str(SKILLS_DIR / package_name))


def _run_script(params, tmp_path):
    """Run the entrypoint script with the real runner command.

    Returns (returncode, stdout_text, stderr_text).
    """
    from src.gateway.skill_runtime import build_command

    run_dir = tmp_path / f"run-{PACKAGE}"
    run_dir.mkdir(parents=True, exist_ok=True)
    input_path = run_dir / "input.json"
    input_path.write_text(json.dumps(params, ensure_ascii=False),
                          encoding="utf-8")
    script_path = SKILLS_DIR / PACKAGE / SCRIPT
    argv = build_command("python", str(script_path), str(run_dir),
                         str(input_path))
    env = dict(os.environ)
    env["JARVIS_ALLOW_NETWORK"] = "0"
    proc = subprocess.run(argv, capture_output=True, text=True,
                          timeout=60, cwd=str(run_dir))
    return proc.returncode, proc.stdout, proc.stderr


def _run_ok(params, tmp_path):
    """Run a script and return its parsed JSON result (asserting ok)."""
    from src.gateway.skill_runtime import _parse_result

    rc, stdout, stderr = _run_script(params, tmp_path)
    assert rc == 0, f"{PACKAGE} exit {rc}: {stderr[-500:]}"
    summary, payload, kind = _parse_result(stdout, rc)
    assert kind == "json", f"{PACKAGE} stdout is not JSON: {stdout[:200]}"
    assert isinstance(payload, dict)
    return payload


# ---------------------------------------------------------------------- #
# 1. Package layer: inspect (parse) — zero unsupported fields
# ---------------------------------------------------------------------- #

def test_package_inspects_clean():
    summary = _inspect(PACKAGE)
    assert summary["name"] == "general-search"
    assert summary["version"] == "1.0.0"
    assert summary["author"] == "Jarvis"
    assert summary["category"] == "general"
    assert summary["source_tier_declared"] == "own"
    assert summary["has_scripts"] is True
    entrypoints = summary["entrypoints"]
    assert [e["id"] for e in entrypoints] == [ENTRYPOINT]
    assert entrypoints[0]["interpreter"] == "python"
    unsupported = [r for r in summary["import_report"]
                   if r.get("status") == "unsupported"]
    assert unsupported == [], f"unsupported frontmatter: {unsupported}"
    assert summary["dependencies_satisfied"] is True


# ---------------------------------------------------------------------- #
# 2. Fixture: normalize + dedupe + score sort + date tiebreak
# ---------------------------------------------------------------------- #

def test_search_fixture(tmp_path):
    result = _run_ok(SEARCH_FIXTURE, tmp_path)
    assert result["skill"] == "general-search"
    assert result["version"] == "1.0.0"
    assert result["normalized_query"] == "solar panel efficiency"
    assert result["query"] == "solar panel efficiency"
    assert result["live_fetch"] is False
    assert result["input_count"] == 6
    assert result["duplicates_removed"] == 1
    assert result["total"] == 5

    titles = [r["title"] for r in result["results"]]
    assert titles == [
        "Solar Panel Efficiency Guide",
        "Solar Panel Installation",
        "Solar Panel Maintenance",
        "Battery Storage",
        "Wind Turbine Guide",
    ]
    by_title = {r["title"]: r for r in result["results"]}
    assert by_title["Solar Panel Efficiency Guide"]["score"] == 3
    assert by_title["Solar Panel Efficiency Guide"]["matched_terms"] == [
        "solar", "panel", "efficiency"]
    assert by_title["Solar Panel Installation"]["score"] == 2
    assert by_title["Solar Panel Maintenance"]["score"] == 2
    assert by_title["Solar Panel Maintenance"]["published"] is None
    assert by_title["Battery Storage"]["score"] == 1
    assert by_title["Wind Turbine Guide"]["score"] == 0
    # The duplicate URL (case + trailing slash) kept only the first copy.
    urls = [r["url"] for r in result["results"]]
    assert urls.count("https://example.com/solar-guide") == 1
    assert "HTTPS://EXAMPLE.COM/solar-guide/" not in urls


def test_search_date_tiebreak(tmp_path):
    result = _run_ok(DATE_FIXTURE, tmp_path)
    assert result["normalized_query"] == "solar"
    assert [r["title"] for r in result["results"]] == [
        "Solar B", "Solar A", "Solar C"]
    assert all(r["score"] == 1 for r in result["results"])


# ---------------------------------------------------------------------- #
# 3. Boundary: empty candidate list does not error
# ---------------------------------------------------------------------- #

def test_search_empty_candidates(tmp_path):
    result = _run_ok({"query": "solar", "candidates": []}, tmp_path)
    assert result["results"] == []
    assert result["total"] == 0
    assert result["input_count"] == 0
    assert result["duplicates_removed"] == 0
    assert result["live_fetch"] is False


# ---------------------------------------------------------------------- #
# 4. Invalid inputs fail with exit 1 + failed status
# ---------------------------------------------------------------------- #

def test_search_invalid_inputs(tmp_path):
    rc, stdout, _ = _run_script({"query": "", "candidates": []}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    rc, stdout, _ = _run_script(
        {"query": "solar", "candidates": "not a list"}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    rc, stdout, _ = _run_script({"query": "solar"}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"


# ---------------------------------------------------------------------- #
# 5. SKILL.md body carries the playbook (steps / acceptance), not a stub
# ---------------------------------------------------------------------- #

def test_skill_md_body_is_a_playbook():
    text = (SKILLS_DIR / PACKAGE / "SKILL.md").read_text(encoding="utf-8")
    assert ENTRYPOINT in text
    assert "验收口径" in text
    assert "步骤" in text
    assert "真机所需" in text
    # Generic skill: no trade-only content.
    assert "1688" not in text
    assert "LIUHAO" not in text
