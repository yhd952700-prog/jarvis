import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES='agency-ai-data-remediation-engineer agency-api-platform-engineer agency-ats-validator-architect agency-autonomous-optimization-architect agency-china-network-engineer agency-cms-developer agency-codebase-onboarding-engineer agency-data-visualization-engineer agency-database-optimizer agency-database-reliability-engineer agency-desktop-app-engineer agency-developer-tooling-engineer agency-drupal-performance agency-drupal-shopping-cart agency-electrical-engineer agency-email-intelligence-engineer agency-embedded-firmware-engineer agency-fea-abaqus-engineer agency-feishu-integration-developer agency-filament-optimization-specialist agency-finops-engineer agency-gaussdb-expert agency-git-workflow-master agency-i18n-engineer agency-identity-access-engineer agency-incident-response-commander agency-iot-fleet-engineer agency-it-service-manager agency-knowledge-graph-engineer agency-llm-post-training-engineer agency-minimal-change-engineer agency-mobile-release-engineer agency-multi-agent-systems-architect agency-network-engineer agency-orgscript-engineer agency-payments-billing-engineer agency-pdf-engine-architect agency-platform-engineer agency-privacy-engineer agency-rapid-prototyper agency-realtime-collaboration-engineer agency-rust-refactoring-specialist agency-search-relevance-engineer agency-section-508-specialist agency-senior-developer agency-servicenow-developer-mentor agency-solidity-smart-contract-engineer agency-technical-writer agency-universal-document-compiler agency-uswds-developer agency-video-streaming-engineer agency-voice-ai-integration-engineer agency-webassembly-engineer agency-wechat-mini-program-developer agency-wordpress-performance agency-wordpress-shopping-cart'.split()
def test_batch2d_landed():
    zh=json.loads((ROOT/'scripts/skill-catalog-zh.json').read_text(encoding='utf-8'))
    notice=(ROOT/'skills/NOTICE.md').read_text(encoding='utf-8')
    catalog=(ROOT/'frontend/src/workbench/skill-catalog.ts').read_text(encoding='utf-8')
    for n in NAMES:
        p=ROOT/'skills'/n/'SKILL.md'; assert p.exists(),n
        t=p.read_text(encoding='utf-8'); assert len(t)<=8100,n
        assert 'Jarvis gate:' in t and 'upstream_commit:' in t,n
        assert not re.search(r'(\.claude/|npm install|npx )',t,re.I),n
        assert n in zh and zh[n][0] and zh[n][1],n
        assert f'| {n} |' in notice,n
        assert f'"{n}"' in catalog,n
