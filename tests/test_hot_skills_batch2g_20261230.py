import json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES='agency-marketing-aeo-foundations agency-marketing-agentic-search-optimizer agency-marketing-ai-citation-strategist agency-marketing-app-store-optimizer agency-marketing-baidu-seo-specialist agency-marketing-bilibili-content-strategist agency-marketing-book-co-author agency-marketing-carousel-growth-engine agency-marketing-china-ecommerce-operator agency-marketing-china-market-localization-strategist agency-marketing-content-creator agency-marketing-cross-border-ecommerce agency-marketing-developer-community-builder agency-marketing-douyin-strategist agency-marketing-email-strategist agency-marketing-global-podcast-strategist agency-marketing-growth-hacker agency-marketing-instagram-curator agency-marketing-kuaishou-strategist agency-marketing-linkedin-content-creator agency-marketing-livestream-commerce-coach agency-marketing-multi-platform-publisher agency-marketing-podcast-strategist agency-marketing-pr-communications-manager agency-marketing-private-domain-operator agency-marketing-reddit-community-builder agency-marketing-seo-specialist agency-marketing-short-video-editing-coach agency-marketing-social-media-strategist agency-marketing-tiktok-strategist agency-marketing-twitter-engager agency-marketing-video-optimization-specialist agency-marketing-wechat-official-account agency-marketing-weibo-strategist agency-marketing-x-twitter-intelligence-analyst agency-marketing-xiaohongshu-specialist agency-marketing-zhihu-strategist'.split()
def test_batch2g_landed():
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
