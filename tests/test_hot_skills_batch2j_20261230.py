import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES='copy-editing copywriting cro directory-submissions emails events free-tools image influencer-marketing launch lead-magnets link-building marketing-council marketing-ideas marketing-loops marketing-plan marketing-psychology offers onboarding paywalls popups programmatic-seo prospecting public-relations referrals reverse-engineer-marketing revops schema seo-audit signup site-architecture sms social video bmad-customize bmad-facilitate bmad-shard-pro bmad bmod-core-tools bmad-creative-agent-director bmad-founder-agent-advisor bmad-agent-po bmad-build-auto bmad-project-context bmad-walkthrough bmod-method bmad-eval bmad-toolsmith bmod-toolsmith'.split()
def test_batch2j_landed():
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
