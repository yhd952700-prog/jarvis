"""前16经营/创作/音乐界面入口守卫（2026-12-24 B片）。

可用12项有真入口（经 JarvisAdapter 调后端，失败如实未连接）；
未建4项只有登记行、无按钮无假路由；不新增一级入口。
八项路由/字段已对齐网关实盘 src/gateway/biz_api.py（A片
d4e23147e）：全走 /v1/biz/*、全带 space_id、文件字节 data_b64。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")

ADAPTER_METHODS = (
    "bizListQuotes", "bizQuotePrice", "bizFollowup",
    "createSupportTicket", "listSupportTickets", "closeSupportTicket",
    "bizListContracts", "bizAddContract", "bizDueContracts",
    "bizSupplierOffer", "bizSupplierCompare",
    "createSocialDrafts", "createSocialDue", "createSocialAdd",
    "createSocialPublishRequest", "createSocialCancel",
    "createImageBatch",
    "createSeoCheck", "createSeoReports",
    "musicPlaylists", "musicCreatePlaylist", "musicDeletePlaylist",
    "musicTracks", "musicAddTrack", "musicMetadata",
    "musicMidiAnalyze", "musicMidiTranspose",
)

USABLE = (
    "报价单 / 客户跟进", "售后工单", "渠道分发", "合同到期提醒",
    "供应商比价", "社媒排期", "批量修图", "SEO 文章检查",
    "歌单", "曲目与版权素材", "编曲（MIDI 分析与移调",
)

UNBUILT = ("短视频剪辑", "直播助手", "作曲", "混音")


def test_adapter_methods_exported_and_called():
    for method in ADAPTER_METHODS:
        assert f"{method}: {method}" in HTML, method
        assert f"A.{method}" in HTML, method


def test_routes_match_gateway_biz_api():
    # 存量三簇（报价/工单/渠道）不变
    for route in ('"/v1/external-requests"', '"/v1/support/tickets"',
                  '"/v1/channels"'):
        assert route in HTML, route
    # 八项实际路由（biz_api.py 逐条）：adapter 以 prefix+path 拼接
    for call in (
            'f16Get("/v1/biz", "/contracts", spaceId)',
            'f16Post("/v1/biz", "/contracts", spaceId, body)',
            'f16Get("/v1/biz", "/contracts/due", spaceId,',
            'f16Post("/v1/biz", "/supplier-offers", spaceId, body)',
            'f16Post("/v1/biz", "/supplier-compare", spaceId,',
            'f16Get("/v1/biz", "/social-drafts", spaceId)',
            'f16Get("/v1/biz", "/social-drafts/due", spaceId,',
            'f16Post("/v1/biz", "/social-drafts", spaceId, body)',
            '"/request-publish", spaceId, {}',
            '"/cancel", spaceId, {}',
            'f16Post("/v1/biz", "/image-batch/convert", spaceId, body)',
            'f16Post("/v1/biz", "/seo/analyze", spaceId, body)',
            'f16Get("/v1/biz", "/seo/reports", spaceId)',
            'f16Get("/v1/biz", "/playlists", spaceId)',
            'f16Post("/v1/biz", "/playlists", spaceId,',
            'request("/v1/biz/playlists/" +',
            'f16Get("/v1/biz", "/playlists/" +',
            'f16Post("/v1/biz", "/playlists/" +',
            'f16Post("/v1/biz", "/audio-metadata/parse", spaceId, body)',
            'f16Post("/v1/biz", "/midi/parse", spaceId, body)',
            'f16Post("/v1/biz", "/midi/transpose", spaceId, body)',
    ):
        assert call in HTML, call
    # 对齐前假设契约清零
    for assumed in ('"/v1/create"', '"/v1/audio"', "/contract-expiry",
                    '"/seo-check"', '"/seo-reports"', '"/image-batch"',
                    '"/metadata"', "/midi/analyze", "data_base64"):
        assert assumed not in HTML, assumed
    # 未建四项无假路由
    for fake in ("/v1/compose", "/v1/mixing", "/v1/video-edit",
                 "/v1/short-video", "/v1/livestream", "/v1/live-stream"):
        assert fake not in HTML, fake


def test_fields_match_gateway_models():
    # 文件字节恒 data_b64；元数据另带 filename/license_note
    assert "data_b64:String(r.result" in HTML
    assert "{filename:files[0].name," in HTML
    assert "data_b64:files[0].data_b64," in HTML
    assert 'license_note:officeVal("data-wk-music-track-license")' in HTML
    assert "var body={data_b64:files[0].data_b64};" in HTML
    assert "body.semitones=" in HTML
    # 元数据只支持 WAV/MP3（网关 422 口径前置到 accept）
    assert '".wav,.mp3"' in HTML
    # moq 网关 ge=1：空白不送 0；lead_days 0 合法、空白默认 30
    assert 'moq:Number(officeVal("data-wk-biz-sup-moq"))||1,' in HTML
    assert 'lead_days:officeVal("data-wk-biz-contract-lead")===""?30:' in HTML
    # 响应键按网关实盘读，不再猜 .items
    for key in ("d.contracts", "d.drafts", "d.playlists", "d.tracks",
                "d.reports", "d.best", "d.ok", "d.failed"):
        assert key in HTML, key
    for guessed in ("d.contracts||d.items", "d.drafts||d.items",
                    "d.playlists||d.items", "d.tracks||d.items",
                    "d.reports||d.items"):
        assert guessed not in HTML, guessed
    # 详情不展开回传字节
    assert 'k==="data_b64"?"<data_b64 omitted>"' in HTML


def test_usable_entries_and_group_cards_mounted():
    for label in USABLE:
        assert label in HTML, label
    for card in ("经营工具（当前空间）", "创作工具（当前空间）",
                 "音乐工具（当前空间）"):
        assert card in HTML, card
    assert 'if(st.tab==="tasks")frag.appendChild(bizBody());' in HTML
    assert "frag.appendChild(createBody())" in HTML
    assert "frag.appendChild(musicBody())" in HTML


def test_unbuilt_only_register_no_fake_buttons():
    for name in UNBUILT:
        assert f'f16Unbuilt(card,"{name}"' in HTML, name
    assert "未建登记（诚实标注，不假装可用）" in HTML
    # 登记行不带按钮：f16Unbuilt 固定空 acts
    assert "card.appendChild(wkRow(main,[]))}" in HTML
    for act in ('wkBtn("create-video', 'wkBtn("create-live',
                'wkBtn("music-compose', 'wkBtn("music-mix'):
        assert act not in HTML, act


def test_honest_unconnected_and_approval_gates():
    assert "还没连接后端，下面是入口登记面，未读取、不显示假数据。" in HTML
    assert "后端入口还没接通（HTTP" in HTML
    assert "没有显示假数据" in HTML
    # 发送/发布/下单恒审批门文案在位
    assert "发送走审批" in HTML
    assert "不直接发布" in HTML
    assert "不自动下单" in HTML
    assert "不自动续约" in HTML


def test_no_new_top_entry_menu_unchanged():
    for menu in ('"工作"', '"组织架构"', '"连接模型"', '"设置"'):
        assert menu in HTML, menu
    # 命名统一：空间/员工/例行/保险库，无旧名残留于新卡
    for old in ("公司工具", "Bot 工具", "定时任务工具", "金库"):
        assert old not in HTML, old


def test_touch_target_token_44():
    assert "--ctl:44px" in HTML
    assert ".chip{display:inline-flex" in HTML
    assert "min-height:var(--ctl)" in HTML
