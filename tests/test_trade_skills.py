"""Smoke tests for the trade skill trio (capabilities phase, charter ④-5).

Three V7 skill packages under skills/:
- trade-sourcing: screen 1688 page prices -> full-cost pricing -> quote table
- trade-website: read page snapshots -> check against the 24-table -> change list
- trade-social: one product -> five-platform copy + inquiry reply points

Two honest layers on this Linux dev VM (the skill runtime executes
scripts only on Windows, skill_runtime.py non-Windows _launch raises):
1. Package layer: skill_packages.inspect_path + install_from_path
   (parse + registry, fully runnable here).
2. Script layer: each entrypoint script is executed with the exact
   runner command build_command() produces (python -I -X utf8 -c
   _PY_RUNNER), stdin/stdout contract identical to the Windows side.
   run_package itself is NOT called here because it cannot launch on
   Linux; the Windows path (install -> approve -> run_skill) is
   documented in docs/TRADE-SKILLS.md.

Pricing / table / copy facts asserted here come from MEMORY.md:26-28
(full-cost model, tier multipliers, 24-table headlines, site structure,
unified contact points, small-order policy, EN-only copy).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

PACKAGES = {
    "trade-sourcing": "quote",
    "trade-website": "audit",
    "trade-social": "draft",
}

# 公开快照有意排除 skills/trade-*（外贸业务技能不随开源仓发布），
# 测试文件本身保留。三包全缺 = 快照形态，整模块诚实 skip 并写明
# 原因；只缺一部分 = 仓内真损坏，不 skip、照常真跑真红。
if not any((SKILLS_DIR / name).is_dir() for name in PACKAGES):
    pytest.skip(
        "skills/trade-* excluded from this snapshot (trade skills are "
        "not shipped in the public repository); nothing to test here",
        allow_module_level=True,
    )

# ---------------------------------------------------------------------- #
# Fixtures (values from MEMORY.md:26-28, never invented)
# ---------------------------------------------------------------------- #

SOURCING_FIXTURE = {
    "keyword": "sheet mask",
    "order_qty": 1000,
    "offers": [
        {"supplier": "A", "product": "B5 Centella Sheet Mask",
         "cost_usd": 0.06, "moq": 100},
        {"supplier": "B", "product": "B5 Centella Sheet Mask",
         "cost_usd": 0.50, "moq": 500},
        {"supplier": "C", "product": "B5 Centella Sheet Mask",
         "cost_usd": 1.50, "moq": 50},
        {"supplier": "D", "product": "Centella Ampoule",
         "cost_usd": 0.80, "moq": 1000, "flags": ["high_moq"]},
        {"supplier": "E", "product": "Sunscreen SPF50",
         "cost_usd": 0.90, "moq": 100, "flags": ["unquotable"]},
    ],
}

WEBSITE_TABLE = [
    {"sku": "01", "name": "B5 Centella Sheet Mask", "price_usd": 0.21},
    {"sku": "02", "name": "Hyaluronic Acid Mask", "price_usd": 0.15},
    {"sku": "03", "name": "Fruit Hand Cream", "price_usd": 0.17},
    {"sku": "04", "name": "Cushion Foundation", "price_usd": 2.78},
    {"sku": "14", "name": "Floral Chiffon Dress", "price_usd": 7.19},
]

WEBSITE_PAGES = [
    {"sku": "01", "url": "https://liuhaoglobal.com/product/b5-mask/",
     "title": "B5 Centella Sheet Mask", "price_usd": 0.21,
     "image_w": 1920, "image_h": 1280},
    {"sku": "02", "url": "https://liuhaoglobal.com/product/ha-mask/",
     "title": "Hyaluronic Acid Mask", "price_usd": 0.15,
     "image_w": 1920, "image_h": 1280},
    {"sku": "03", "url": "https://liuhaoglobal.com/product/hand-cream/",
     "title": "Fruit Hand Cream", "price_usd": 0.19,
     "image_w": 1920, "image_h": 1280},
    {"sku": "14", "url": "https://liuhaoglobal.com/product/chiffon-dress/",
     "title": "Floral Dress", "price_usd": 7.19,
     "image_w": 1920, "image_h": 1280},
    {"sku": "99", "url": "https://liuhaoglobal.com/product/longtail-x/",
     "title": "Longtail Sourcing Item", "price_usd": 1.00},
]

SOCIAL_PRODUCT = {
    "name": "B5 Centella Sheet Mask",
    "spec": "25ml",
    "price_usd": "0.21",
    "moq": 100,
    "hook_line": "Dull, tired skin by afternoon?",
    "benefit": "One mask, instant calm.",
}


# ---------------------------------------------------------------------- #
# Helpers
# ---------------------------------------------------------------------- #

@pytest.fixture
def isolated_data(monkeypatch, tmp_path):
    """Point the skill store / runtime data dirs at tmp_path.

    Same pattern as tests/gateway/test_skill_runtime.py::_isolate.
    """
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    return tmp_path


def _inspect(package_name):
    from src.gateway.skill_packages import inspect_path

    return inspect_path(str(SKILLS_DIR / package_name))


def _run_script(package_name, entrypoint_id, params, tmp_path):
    """Run an entrypoint script with the real runner command.

    Returns (returncode, stdout_text). The runner command is exactly
    what skill_runtime.build_command() produces on the Windows side;
    only the Windows job-object launch is absent (Linux cannot do it).
    """
    from src.gateway.skill_runtime import build_command

    script_map = {
        "trade-sourcing": "scripts/quote.py",
        "trade-website": "scripts/audit.py",
        "trade-social": "scripts/draft.py",
    }
    run_dir = tmp_path / f"run-{package_name}"
    run_dir.mkdir(parents=True, exist_ok=True)
    input_path = run_dir / "input.json"
    input_path.write_text(json.dumps(params, ensure_ascii=False),
                          encoding="utf-8")
    script_path = SKILLS_DIR / package_name / script_map[package_name]
    argv = build_command("python", str(script_path), str(run_dir),
                         str(input_path))
    env = dict(os.environ)
    env["JARVIS_ALLOW_NETWORK"] = "0"
    proc = subprocess.run(argv, capture_output=True, text=True,
                          timeout=60, cwd=str(run_dir))
    return proc.returncode, proc.stdout, proc.stderr


def _run_ok(package_name, entrypoint_id, params, tmp_path):
    """Run a script and return its parsed JSON result (asserting ok)."""
    from src.gateway.skill_runtime import _parse_result

    rc, stdout, stderr = _run_script(package_name, entrypoint_id, params,
                                     tmp_path)
    assert rc == 0, f"{package_name} exit {rc}: {stderr[-500:]}"
    summary, payload, kind = _parse_result(stdout, rc)
    assert kind == "json", f"{package_name} stdout is not JSON: {stdout[:200]}"
    assert isinstance(payload, dict)
    return payload


# ---------------------------------------------------------------------- #
# 1. Package layer: inspect (parse) — zero unsupported fields
# ---------------------------------------------------------------------- #

@pytest.mark.parametrize("package_name,entrypoint_id", list(PACKAGES.items()))
def test_package_inspects_clean(package_name, entrypoint_id):
    summary = _inspect(package_name)
    assert summary["name"] == package_name
    assert summary["version"] == "1.0.0"
    assert summary["author"] == "Jarvis"
    assert summary["category"] == "trade"
    assert summary["source_tier_declared"] == "own"
    assert summary["has_scripts"] is True
    entrypoints = summary["entrypoints"]
    assert [e["id"] for e in entrypoints] == [entrypoint_id]
    assert entrypoints[0]["interpreter"] == "python"
    unsupported = [r for r in summary["import_report"]
                   if r.get("status") == "unsupported"]
    assert unsupported == [], f"unsupported frontmatter: {unsupported}"
    assert summary["dependencies_satisfied"] is True


# ---------------------------------------------------------------------- #
# 2. Sourcing: tier math + full-cost floor on the fixture
# ---------------------------------------------------------------------- #

def test_sourcing_quote_fixture(tmp_path):
    result = _run_ok("trade-sourcing", "quote", SOURCING_FIXTURE, tmp_path)
    assert result["skill"] == "trade-sourcing"
    assert result["order_qty"] == 1000
    quotes = {q["supplier"]: q for q in result["quotes"]}
    assert sorted(quotes) == ["A", "B", "C", "D"]
    # Cheapest first in the table.
    assert [q["supplier"] for q in result["quotes"]] == ["A", "B", "D", "C"]

    a = quotes["A"]
    assert a["tier_multiplier"] == "3.5"
    assert a["exw_price_usd"] == "0.21"
    # $0.21 at qty 1000 does NOT clear the 25% floor once the $98
    # fixed cost is counted: raised to the floor price, flagged.
    assert a["quoted_price_usd"] == "0.23"
    assert Decimal(a["margin_at_quote"]) >= Decimal("0.25")
    assert any("底线" in note for note in a["notes"])

    b = quotes["B"]
    assert b["tier_multiplier"] == "2.5"
    assert b["exw_price_usd"] == "1.25"
    assert b["quoted_price_usd"] == "1.25"
    assert b["margin_at_quote"] == "0.4465"

    c = quotes["C"]
    assert c["tier_multiplier"] == "2.0"
    assert c["quoted_price_usd"] == "3.00"

    d = quotes["D"]
    assert d["flags"] == ["high_moq"]
    assert any("OEM" in note for note in d["notes"])

    assert [e["supplier"] for e in result["excluded"]] == ["E"]
    assert "不可报价" in result["excluded"][0]["reason"]
    assert "4 家可报" in result["summary"]


def test_sourcing_tier_boundaries(tmp_path):
    params = {
        "keyword": "tier probe",
        "order_qty": 10000,
        "offers": [
            {"supplier": "T1", "product": "P", "cost_usd": 0.09, "moq": 1},
            {"supplier": "T2", "product": "P", "cost_usd": 0.10, "moq": 1},
            {"supplier": "T3", "product": "P", "cost_usd": 1.00, "moq": 1},
            {"supplier": "T4", "product": "P", "cost_usd": 1.01, "moq": 1},
        ],
    }
    result = _run_ok("trade-sourcing", "quote", params, tmp_path)
    tiers = {q["supplier"]: q["tier_multiplier"] for q in result["quotes"]}
    assert tiers == {"T1": "3.5", "T2": "2.5", "T3": "2.5", "T4": "2.0"}


def test_sourcing_invalid_inputs(tmp_path):
    rc, stdout, _ = _run_script(
        "trade-sourcing", "quote",
        {"keyword": "", "order_qty": 100, "offers": [{"supplier": "A"}]},
        tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    rc, stdout, _ = _run_script(
        "trade-sourcing", "quote",
        {"keyword": "x", "order_qty": 0,
         "offers": [{"supplier": "A", "product": "P", "cost_usd": 0.5}]},
        tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"


# ---------------------------------------------------------------------- #
# 3. Website: 24-table audit on the fixture
# ---------------------------------------------------------------------- #

def test_website_audit_fixture(tmp_path):
    result = _run_ok("trade-website", "audit",
                     {"table": WEBSITE_TABLE, "pages": WEBSITE_PAGES},
                     tmp_path)
    assert result["skill"] == "trade-website"
    assert result["checked"] == 5
    assert result["matched"] == 2
    by_field = {(m["sku"], m["field"]): m for m in result["mismatches"]}
    assert ("03", "price") in by_field
    assert by_field[("03", "price")]["table_value"] == "0.17"
    assert by_field[("03", "price")]["page_value"] == "0.19"
    assert "$0.17" in by_field[("03", "price")]["action"]
    assert ("14", "title") in by_field
    assert len(result["mismatches"]) == 2
    assert [m["sku"] for m in result["missing_pages"]] == ["04"]
    assert [u["sku"] for u in result["unknown_pages"]] == ["99"]
    assert "长尾页" in result["unknown_pages"][0]["note"]


def test_website_audit_all_match(tmp_path):
    pages = [
        {"sku": "01", "url": "https://liuhaoglobal.com/product/b5-mask/",
         "title": "B5 Centella Sheet Mask", "price_usd": 0.21,
         "image_w": 1920, "image_h": 1280},
    ]
    result = _run_ok("trade-website", "audit",
                     {"table": WEBSITE_TABLE[:1], "pages": pages}, tmp_path)
    assert result["matched"] == 1
    assert result["mismatches"] == []
    assert result["missing_pages"] == []


# ---------------------------------------------------------------------- #
# 4. Social: five-platform copy + reply points
# ---------------------------------------------------------------------- #

def test_social_draft_fixture(tmp_path, monkeypatch):
    for var in ("JARVIS_TRADE_WHATSAPP", "JARVIS_TRADE_EMAIL",
                "JARVIS_TRADE_SITE"):
        monkeypatch.delenv(var, raising=False)
    import re

    cjk = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff]")
    result = _run_ok("trade-social", "draft",
                     {"hook_type": "A", "product": SOCIAL_PRODUCT}, tmp_path)
    assert result["skill"] == "trade-social"
    assert set(result["platforms"]) == {
        "LinkedIn", "Instagram", "Facebook", "TikTok", "YouTube"}
    for platform, draft in result["platforms"].items():
        assert draft["caption"], platform
        assert not cjk.search(draft["caption"]), platform
        assert not cjk.search(" ".join(draft["hashtags"])), platform
        assert "<your-whatsapp-number>" in draft["caption"], platform
        assert "example.com" in draft["caption"], platform
        assert draft["hook_type"] == "A"
    points = result["inquiry_reply_points"]
    assert len(points) == 7
    joined = " ".join(points)
    assert "25%" in joined
    assert "sample" in joined.lower()
    assert "$50 handling" in joined
    assert "pay in full before shipment" in joined
    assert len(result["escalation_triggers"]) == 4


def test_social_rejects_cjk_hook(tmp_path):
    product = dict(SOCIAL_PRODUCT, hook_line="下午皮肤暗沉怎么办？")
    rc, stdout, _ = _run_script(
        "trade-social", "draft", {"hook_type": "A", "product": product},
        tmp_path)
    assert rc == 1
    assert "中文" in json.loads(stdout)["error"]


# ---------------------------------------------------------------------- #
# 5. Registry: install lands all three, disabled by default
# ---------------------------------------------------------------------- #

def test_install_registers_three_skills_disabled(isolated_data):
    from src.gateway.skill_packages import install_from_path
    from src.gateway.skill_store import SkillStore

    for package_name in PACKAGES:
        install_from_path(str(SKILLS_DIR / package_name), principal="chat")
    records = {r["name"]: r for r in SkillStore().list_records()}
    for package_name in PACKAGES:
        assert package_name in records
        assert records[package_name]["enabled"] is False
        assert records[package_name]["category"] == "trade"


# ---------------------------------------------------------------------- #
# 6. SKILL.md bodies carry the playbook (steps / acceptance), not stubs
# ---------------------------------------------------------------------- #

@pytest.mark.parametrize("package_name,entrypoint_id", list(PACKAGES.items()))
def test_skill_md_body_is_a_playbook(package_name, entrypoint_id):
    text = (SKILLS_DIR / package_name / "SKILL.md").read_text(encoding="utf-8")
    assert entrypoint_id in text
    assert "验收口径" in text
    assert "步骤" in text
    assert "真机所需" in text
    assert "MEMORY.md" in text


def test_social_draft_contact_from_env(tmp_path, monkeypatch):
    """联系方式走环境变量注入：设了 env，文案/CTA/回复要点用注入值。"""
    monkeypatch.setenv("JARVIS_TRADE_WHATSAPP", "+000 0000 0000")
    monkeypatch.setenv("JARVIS_TRADE_EMAIL", "sales@example.org")
    monkeypatch.setenv("JARVIS_TRADE_SITE", "shop.example.org")
    result = _run_ok("trade-social", "draft",
                     {"hook_type": "A", "product": SOCIAL_PRODUCT}, tmp_path)
    for platform, draft in result["platforms"].items():
        assert "+000 0000 0000" in draft["caption"], platform
        assert "shop.example.org" in draft["caption"], platform
        assert "sales@example.org" in draft["cta"], platform
    assert any("+000 0000 0000" in point
               for point in result["inquiry_reply_points"])
