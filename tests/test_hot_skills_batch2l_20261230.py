import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES='agency-strategy-executive-brief agency-strategy-quickstart agency-strategy-nexus agency-strategy-agent-activation-prompts agency-strategy-handoff-templates agency-strategy-phase-0-discovery agency-strategy-phase-1-strategy agency-strategy-phase-2-foundation agency-strategy-phase-3-build agency-strategy-phase-4-hardening agency-strategy-phase-5-launch agency-strategy-phase-6-operate agency-strategy-scenario-enterprise-feature agency-strategy-scenario-incident-response agency-strategy-scenario-marketing-campaign agency-strategy-scenario-startup-mvp speckit-analyze speckit-checklist speckit-clarify speckit-constitution speckit-converge speckit-implement speckit-plan speckit-tasks open-design-aster-atelier open-design-audio-jingle open-design-blog-post open-design-clinical-case-report open-design-contact-widget open-design-dashboard open-design-dating-web open-design-dcf-valuation open-design-digital-eguide open-design-docs-page open-design-email-marketing open-design-eng-runbook open-design-finance-report open-design-flowai-live-dashboard-template open-design-gamified-app open-design-github-dashboard open-design-guizang-ppt open-design-hr-onboarding open-design-html-ppt-course-module open-design-html-ppt-graphify-dark-graph open-design-html-ppt-hermes-cyber-terminal open-design-html-ppt-knowledge-arch-blueprint open-design-html-ppt-obsidian-claude-gradient open-design-html-ppt-pitch-deck open-design-html-ppt-presenter-mode-reveal open-design-html-ppt-product-launch open-design-html-ppt-taste-brutalist open-design-html-ppt-taste-editorial open-design-html-ppt-tech-sharing open-design-html-ppt-testing-safety-alert'.split()
def test_batch2l_landed():
    zh=json.loads((ROOT/'scripts/skill-catalog-zh.json').read_text(encoding='utf-8'))
    notice=(ROOT/'skills/NOTICE.md').read_text(encoding='utf-8')
    catalog=(ROOT/'frontend/src/workbench/skill-catalog.ts').read_text(encoding='utf-8')
    for n in NAMES:
        p=ROOT/'skills'/n/'SKILL.md'; assert p.exists(),n
        t=p.read_text(encoding='utf-8'); assert len(t)<=8100,n
        assert 'Jarvis gate:' in t and 'upstream_commit:' in t,n
        assert not re.search(r'(\.claude/|npm install|npx )',re.sub(r'upstream_path:.*','',t),re.I),n
        assert n in zh and zh[n][0] and zh[n][1],n
        assert f'| {n} |' in notice,n
        assert f'"{n}"' in catalog,n
