"""batch t3: ui2 工作台插件启动状态面（设置·通用折叠卡）。

/v1/startup 的 plugins 真值此前只在桌面启动门可见，ui2 无状态面。
本面经 adapter.startupPlugins 取数（index 零 /v1/ 直连），默认折叠
不占常驻面；原型未连接/读取失败/字段缺失都明示，不摆假计数。
真网关桌面+手机实测证据见 JOURNAL-t3-plugin-surface.md。
"""
from __future__ import annotations

import collections
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8") + (ROOT / "ui2-workbench" / "assets" / "host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）


def test_adapter_startup_plugins_reads_startup_truth():
    assert "function startupPlugins()" in ADAPTER
    assert 'request("/v1/startup")' in ADAPTER
    assert "startupPlugins: startupPlugins" in ADAPTER
    # 字段缺失如实 unknown + missing，不编造 idle/done 假计数
    assert 'status: "unknown"' in ADAPTER
    assert "missing: true" in ADAPTER
    # 失败明细只透传后端脱敏字段
    assert "f.plugin_id" in ADAPTER and "f.error" in ADAPTER


def test_index_zero_direct_api_paths():
    # 清理版单文件入口（等强退役）：剥掉内嵌 adapter 段后，页面
    # 代码零直连 API 路径、零 fetch；全部请求只走 JarvisAdapter。
    # 例外仅一处且须精确：Service Worker 注册路径（非 API 请求）。
    # 注释中「真源=/v1/...」为文档标注、非可执行路径，不计直连。
    start = INDEX.index("/* adapter.js 内嵌")
    seg_start = INDEX.rindex("<script>", 0, start)
    seg_end = INDEX.index("</script>", start) + len("</script>")
    adapter_seg = INDEX[seg_start:seg_end]
    assert "/v1/" in adapter_seg  # 剥的确实是 adapter 段，非整页
    rest = INDEX[:seg_start] + INDEX[seg_end:]
    assert rest.count('"/v1/') == 1
    assert 'serviceWorker.register("/v1/push/sw.js"' in rest
    assert "'/v1/" not in rest and "`/v1/" not in rest
    assert "fetch(" not in rest and "XMLHttpRequest" not in rest


def test_plugin_card_folded_in_settings_general():
    # 第四批语义合并：settings 骨架槽位 + cards-island PluginCard
    # 唯一渲染面，旧 HTML 渲染器与 settings 重复行已删。
    # settings 骨架槽位随 settings island 迁 secondary chunk（带空格）
    secondary = (ROOT / "ui2-workbench" / "assets" /
                 "secondary-islands.js").read_text(encoding="utf-8")
    assert '"data-jc-card": "plugin"' in secondary
    # 懒 chunk 内五岛真接线直调后端（batch15 口径），不再是零
    # /v1/；逐字枚举现行路径集（同 test_draft_ui 登记），新增
    # 后端路径进 chunk 必须同批登记，不许静默扩面。
    assert collections.Counter(re.findall(
        r"/v1/[A-Za-z0-9_./${}?=&-]*", secondary)) == {
        "/v1/channels/": 4, "/v1/memory/entries/": 2,
        "/v1/skills/": 2, "/v1/skills/approvals/": 2,
        "/v1/memory/entries?limit=100&q=": 1,
        "/v1/memory/entries": 1, "/v1/channels": 1,
        "/v1/skills": 1, "/v1/text-tools/catalog": 1,
        "/v1/text-tools/run/": 1}
    assert "pluginStatusCardHTML" not in INDEX + secondary
    assert "mountSettingsIsland" in INDEX
    # 默认折叠的二级面，不新增常驻 clutter
    assert "adv-group" in INDEX and "adv-fold" in INDEX
    assert "pluginToggle" in INDEX and "onPluginToggle" in INDEX
    assert "插件启动状态" in INDEX


def test_plugin_card_shows_counts_and_failures():
    for label in ("插件总数", "已激活", "待激活", "激活失败", "失败明细"):
        assert label in INDEX
    # 状态枚举人话映射齐全（与后端 idle/disabled/pending/running/
    # done/failed/unknown 对齐）
    for status in ("idle", "disabled", "pending", "running", "done",
                   "failed", "unknown"):
        assert status + ":" in INDEX
    # 失败插件名与原因经 React 文本节点渲染自动转义，不裸插 HTML
    assert "f.pluginId" in INDEX
    assert "f.error" in INDEX
    cards = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
        encoding="utf-8")
    assert "{f.pluginId}" in cards and "{f.error}" in cards
    assert "dangerouslySetInnerHTML" not in cards


def test_plugin_card_honest_when_not_connected_or_failed():
    assert "还没连接后端，连接后展开这里查看插件启动状态。" in INDEX
    assert "插件启动状态读取失败" in INDEX
    assert "后端这次没有提供插件启动状态" in INDEX
    # 激活中明示核心可用 + 自动刷新到终态
    assert "核心功能已可用，插件还在逐个激活" in INDEX
