import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES='agency-accounts-payable-agent agency-agentic-identity-trust agency-agents-orchestrator agency-automation-governance-architect agency-business-strategist agency-change-management-consultant agency-chief-financial-officer agency-corporate-training-designer agency-customer-service agency-customer-success-manager agency-data-consolidation-agent agency-data-privacy-officer agency-esg-sustainability-officer agency-government-digital-presales-consultant agency-grant-writer agency-healthcare-aging-parent-care-companion agency-healthcare-customer-service agency-healthcare-marketing-compliance agency-hospitality-guest-services agency-hr-onboarding agency-identity-graph-operator agency-language-translator agency-legal-billing-time-tracking agency-legal-client-intake agency-legal-document-review agency-loan-officer-assistant agency-lsp-index-engineer agency-ma-integration-manager agency-medical-billing-coding-specialist agency-operations-manager agency-organizational-psychologist agency-personal-growth-mentor agency-real-estate-buyer-seller agency-recruitment-specialist agency-report-distribution-agent agency-resume-tailor agency-retail-customer-returns agency-sales-data-extraction-agent agency-sales-outreach agency-specialized-chief-of-staff agency-specialized-civil-engineer agency-specialized-codebase-archaeologist agency-specialized-cultural-intelligence-strategist agency-specialized-developer-advocate agency-specialized-document-generator agency-specialized-fedramp-rmf-compliance agency-specialized-focus-music-architect agency-specialized-french-consulting-market agency-specialized-korean-business-navigator agency-specialized-master-plan-architect agency-specialized-mcp-builder agency-specialized-model-qa agency-specialized-pricing-analyst agency-specialized-salesforce-architect agency-specialized-strategy-duel-agent agency-specialized-workflow-architect agency-study-abroad-advisor agency-supply-chain-strategist agency-zk-steward'.split()
def test_batch2f_landed():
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
