"""Eight hot skill houses, batch 4 bulk landing (2026-12-30). Hughes approved all eight; docs only, scripts/hooks/host refs stripped, 8000 budget, NOTICE + Chinese copy. Host-only/duplicate/paid-wallet/cookie-session skills NOT landed."""
from __future__ import annotations
import json
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
LANDED = {'angular-developer': 'affaan-m/ECC', 'cisco-ios-patterns': 'affaan-m/ECC', 'codehealth-mcp': 'affaan-m/ECC', 'counterparty-channel-discipline': 'affaan-m/ECC', 'defi-amm-security': 'affaan-m/ECC', 'dmux-workflows': 'affaan-m/ECC', 'energy-procurement': 'affaan-m/ECC', 'evm-token-decimals': 'affaan-m/ECC', 'healthcare-cdss-patterns': 'affaan-m/ECC', 'healthcare-emr-patterns': 'affaan-m/ECC', 'healthcare-eval-harness': 'affaan-m/ECC', 'homelab-network-readiness': 'affaan-m/ECC', 'homelab-network-setup': 'affaan-m/ECC', 'homelab-pihole-dns': 'affaan-m/ECC', 'homelab-vlan-segmentation': 'affaan-m/ECC', 'homelab-wireguard-vpn': 'affaan-m/ECC', 'ios-icon-gen': 'affaan-m/ECC', 'issue-review': 'affaan-m/ECC', 'jira-integration': 'affaan-m/ECC', 'laravel-plugin-discovery': 'affaan-m/ECC', 'llm-trading-agent-security': 'affaan-m/ECC', 'mailtrap-email-integration': 'affaan-m/ECC', 'motion-advanced': 'affaan-m/ECC', 'nanoclaw-repl': 'affaan-m/ECC', 'nasiko-control-plane': 'affaan-m/ECC', 'netmiko-ssh-automation': 'affaan-m/ECC', 'network-bgp-diagnostics': 'affaan-m/ECC', 'network-config-validation': 'affaan-m/ECC', 'network-interface-health': 'affaan-m/ECC', 'nodejs-keccak256': 'affaan-m/ECC', 'nutrient-document-processing': 'affaan-m/ECC', 'openclaw-persona-forge': 'affaan-m/ECC', 'platform-factory': 'affaan-m/ECC', 'production-scheduling': 'affaan-m/ECC', 'rails-patterns': 'affaan-m/ECC', 'recsys-pipeline-architect': 'affaan-m/ECC', 'scientific-db-openalex-database': 'affaan-m/ECC', 'scientific-db-pubmed-database': 'affaan-m/ECC', 'scientific-db-uspto-database': 'affaan-m/ECC', 'scientific-pkg-gget': 'affaan-m/ECC', 'scientific-thinking-literature-review': 'affaan-m/ECC', 'scientific-thinking-scholar-evaluation': 'affaan-m/ECC', 'social-graph-ranker': 'affaan-m/ECC', 'taste-application': 'affaan-m/ECC', 'benchmark-models': 'garrytan/gstack', 'canary': 'garrytan/gstack', 'codex': 'garrytan/gstack', 'design-motion': 'garrytan/gstack', 'design-taste': 'garrytan/gstack', 'digital-twin': 'garrytan/gstack', 'gstack-plan': 'garrytan/gstack', 'ios-clean': 'garrytan/gstack', 'ios-design-review': 'garrytan/gstack', 'ios-fix': 'garrytan/gstack', 'ios-qa': 'garrytan/gstack', 'land-and-deploy': 'garrytan/gstack', 'landing-report': 'garrytan/gstack', 'make-pdf': 'garrytan/gstack', 'plan-devex-review': 'garrytan/gstack', 'plan-tune': 'garrytan/gstack', 'port': 'garrytan/gstack', 'setup-deploy': 'garrytan/gstack'}
HOST_RE = re.compile(r"CLAUDE_SKILL_DIR|~/\.claude|\.claude/|gstack-config|check-careful|careful-session|^hooks:", re.MULTILINE)
def test_batch4_landed_docs_only():
    notice = (ROOT / "skills/NOTICE.md").read_text(encoding="utf-8")
    zh = json.loads((ROOT / "scripts/skill-catalog-zh.json").read_text(encoding="utf-8"))
    for name, upstream in LANDED.items():
        skill_dir = ROOT / "skills" / name
        text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        assert len(text) <= 8000, (name, len(text))
        assert not HOST_RE.search(text), name
        assert f"name: {name}" in text, name
        assert name in zh and zh[name][0] and zh[name][1], name
        assert name in notice and upstream in notice, name
        for p in skill_dir.rglob("*"):
            if p.is_file():
                assert p.suffix == ".md", (name, p)
def test_no_duplicate_or_host_only():
    for name in ("tdd-workflow", "gstack-upgrade", "setup-browser-cookies", "scrape"):
        assert not (ROOT / "skills" / name).exists(), name
