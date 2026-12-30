import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES='mem-2026 mem-babysit mem-backup-setup mem-build-and-release mem-build mem-ccs-align mem-childhood mem-cloud-sync mem-codex-setup mem-design-is mem-do mem-gbrain mem-how-it-works mem-make-plan mem-me mem-mode-creator mem-oh-my-issues mem-owner-goals mem-pathfinder mem-release mem-repo-index-trace mem-request-progress mem-screenpipe mem-set-mode mem-top-of-mind mem-version-bump mem-what-the mem-wowerpoint hindsight-code-review hindsight-figure hindsight-hs-release hindsight-ship-it hindsight-triage hindsight-coding-agent-setup hindsight-coding-agent hindsight-recall hindsight-bot-handoff hindsight-memory-setup hindsight-routine-memory uiux-brand uiux-design-system uiux-design uiux-slides uiux-ui-styling ui-ux-pro-max understand-chat understand-dashboard understand-diff understand-domain understand-figma understand-knowledge understand-onboard understand-publish understand'.split()
def test_batch2k_landed():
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
