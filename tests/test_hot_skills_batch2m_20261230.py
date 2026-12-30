import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES='open-design-html-ppt-weekly-report open-design-html-ppt-xhs-pastel-card open-design-html-ppt-xhs-white-editorial open-design-html-ppt-zhangzara-8-bit-orbit open-design-html-ppt-zhangzara-biennale-yellow open-design-html-ppt-zhangzara-block-frame open-design-html-ppt-zhangzara-blue-professional open-design-html-ppt-zhangzara-bold-poster open-design-html-ppt-zhangzara-broadside open-design-html-ppt-zhangzara-capsule open-design-html-ppt-zhangzara-cartesian open-design-html-ppt-zhangzara-cobalt-grid open-design-html-ppt-zhangzara-coral open-design-html-ppt-zhangzara-creative-mode open-design-html-ppt-zhangzara-daisy-days open-design-html-ppt-zhangzara-editorial-tri-tone open-design-html-ppt-zhangzara-grove open-design-html-ppt-zhangzara-long-table open-design-html-ppt-zhangzara-mat open-design-html-ppt-zhangzara-monochrome open-design-html-ppt-zhangzara-neo-grid-bold open-design-html-ppt-zhangzara-peoples-platform open-design-html-ppt-zhangzara-pin-and-paper open-design-html-ppt-zhangzara-pink-script open-design-html-ppt-zhangzara-playful open-design-html-ppt-zhangzara-raw-grid open-design-html-ppt-zhangzara-retro-windows open-design-html-ppt-zhangzara-retro-zine open-design-html-ppt-zhangzara-sakura-chroma open-design-html-ppt-zhangzara-scatterbrain open-design-html-ppt-zhangzara-signal open-design-html-ppt-zhangzara-soft-editorial open-design-html-ppt-zhangzara-stencil-tablet open-design-html-ppt-zhangzara-studio open-design-html-ppt-zhangzara-vellum open-design-html-ppt open-design-hyperframes open-design-ib-pitch-book open-design-image-poster open-design-invoice open-design-kami-deck open-design-kami-landing open-design-kanban-board open-design-last30days open-design-live-artifact open-design-live-dashboard open-design-magazine-poster open-design-meeting-notes open-design-mobile-app open-design-mobile-onboarding open-design-motion-frames open-design-open-design-landing-deck open-design-open-design-landing open-design-orbit-general'.split()
def test_batch2m_landed():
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
