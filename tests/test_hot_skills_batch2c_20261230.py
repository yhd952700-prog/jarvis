import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES="agency-brand-guardian agency-image-prompt-engineer agency-inclusive-visuals-specialist agency-persona-walkthrough agency-ui-designer agency-ui-finish-gate-reviewer agency-ux-architect agency-ux-researcher agency-visual-storyteller agency-whimsy-injector agency-ai-engineer agency-code-reviewer agency-data-engineer agency-devops-automator agency-frontend-developer agency-mobile-app-builder agency-prompt-engineer agency-rag-pipeline-engineer agency-software-architect agency-sre mem-knowledge-agent mem-learn-codebase mem-smart-explore mem-timeline-report mem-weekly-digests mem-agent-cost-report mem-handoff mem-standup hindsight-architect hindsight-cloud hindsight-docs hindsight-local hindsight-self-hosted hindsight-retain hindsight-reflect hindsight-context bmad-advanced-elicitation bmad-deep-recon bmad-distill bmad-forge-idea bmad-party-mode bmad-review bmad-agent-analyst bmad-agent-architect bmad-agent-dev bmad-agent-pm bmad-agent-ux-designer bmad-build bmad-code-review bmad-retrospective taste-skill taste-brand-mark taste-character taste-illustrate taste-index taste-objects taste-operations taste-photographic taste-print taste-signal taste-space taste-type taste-workspace".split()
def test_batch2c_landed():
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
