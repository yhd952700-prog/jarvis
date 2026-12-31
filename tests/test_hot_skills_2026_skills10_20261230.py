import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES=['3d-printing', 'acquire-codebase-knowledge', 'acreadiness-assess', 'acreadiness-generate-instructions', 'acreadiness-policy', 'activity-log', 'ad-campaign-analyzer', 'add-educational-comments', 'adobe-after-effects-integrations', 'adobe-after-effects-scripting', 'adobe-illustrator-integrations', 'adobe-illustrator-scripting', 'agent-architecture', 'agent-governance', 'agent-owasp-compliance', 'agent-skill-stack', 'agent-supply-chain', 'agentic-eval', 'ai-prompt-engineering-safety-review', 'ai-ready', 'anti-ui-slop', 'api-breaking-change-detector', 'appinsights-instrumentation', 'apple-appstore-reviewer', 'arch-linux-triage', 'architecture-blueprint-generator', 'arduino-azure-iot-edge-integration', 'arize-ai-provider-integration', 'arize-annotation', 'arize-dataset', 'arize-evaluator', 'arize-experiment', 'arize-instrumentation', 'arize-link', 'arize-prompt-optimization', 'arize-trace', 'aspire', 'aspnet-minimal-api-openapi', 'audit-integrity', 'automate-this', 'autoresearch', 'aws-cdk-python-setup', 'aws-cloudwatch-investigation', 'aws-cost-optimize', 'aws-resource-health-diagnose']
def test_hot_2026_skills10_landed():
    zh=json.loads((ROOT/"scripts/skill-catalog-zh.json").read_text(encoding="utf-8"))
    notice=(ROOT/"skills/NOTICE.md").read_text(encoding="utf-8")
    catalog=(ROOT/"frontend/src/workbench/skill-catalog.ts").read_text(encoding="utf-8")
    for n in NAMES:
        assert (ROOT/"skills"/n/"SKILL.md").is_file(), n
        assert n in zh and zh[n][0] and zh[n][1], n
        assert f"| {n} |" in notice, n
        assert f'"{n}"' in catalog, n
        bad=[p for p in (ROOT/"skills"/n).rglob("*") if p.is_file() and p.suffix!=".md"]
        assert not bad, (n,bad)
