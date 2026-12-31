import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES='open-design-orbit-github open-design-orbit-gmail open-design-orbit-linear open-design-orbit-notion open-design-pm-spec open-design-pricing-page open-design-replit-deck open-design-saas-landing open-design-simple-deck open-design-social-carousel open-design-social-media-dashboard open-design-social-media-matrix-tracker-template open-design-sprite-animation open-design-team-okrs open-design-trading-analysis-dashboard-template open-design-tweaks open-design-video-shortform open-design-waitlist-page open-design-web-prototype open-design-web-prototype-taste-brutalist open-design-web-prototype-taste-editorial open-design-web-prototype-taste-soft open-design-webgl-experience open-design-weekly-update open-design-wireframe-annotated open-design-wireframe-greybox open-design-wireframe-mobile-flow open-design-wireframe-sketch open-design-worker-visualizer open-design-x-research'.split()
def test_batch2n_landed():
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
