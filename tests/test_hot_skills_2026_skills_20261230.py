import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES=['security-audit', 'hallmark', 'agent-platform-access-audit', 'agent-platform-agent-registry', 'agent-platform-alert-configuration', 'agent-platform-architecture', 'agent-platform-autorater-customization', 'agent-platform-deploy', 'agent-platform-endpoint-management', 'agent-platform-eval-flywheel', 'agent-platform-inference', 'agent-platform-migrate-from-ai-studio', 'agent-platform-model-registry', 'agent-platform-prompt-management', 'agent-platform-rag-engine-management', 'agent-platform-skill-registry', 'agent-platform-troubleshooting', 'agent-platform-tuning', 'agent-platform-tuning-management', 'alloydb-basics', 'api-gateway-backend-security-and-rate-limiting', 'api-gateway-mcp-server', 'api-gateway-openapi-spec-authoring', 'api-gateway-troubleshooting', 'apigee-agent-gateway-governance', 'application-design-center-design-deploy', 'application-integration-authoring', 'application-integration-basics', 'application-integration-troubleshooting', 'artifact-registry-troubleshooting', 'assured-workloads-basics', 'assuredworkloads-environment-assessor', 'assuredworkloads-frameworks-author', 'assuredworkloads-frameworks-navigator', 'assuredworkloads-violation-assessor', 'assuredworkloads-violation-remediation', 'bigquery-ai-ml', 'bigquery-basics', 'bigquery-bigframes', 'bigquery-migration-data-exporter', 'bigquery-migration-data-loader', 'bigquery-migration-metadata-extractor', 'bigquery-migration-sql-translator', 'bigquery-migration-validator', 'bigquery-observability', 'bigquery-optimization', 'bigquery-search', 'bigquery-troubleshooting', 'bigquery-udfs', 'bigtable-basics', 'cloud-armor-crs-rule-upgrader', 'cloud-build-basics', 'cloud-databases-onboarding', 'cloud-logging-configuration-basics', 'cloud-logging-cross-project-configuration', 'cloud-logging-finops', 'cloud-logging-query-generation', 'cloud-monitoring-alert-configuration', 'cloud-monitoring-chart-generation', 'cloud-monitoring-list-time-series-request']
def test_hot_2026_skills_landed():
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
