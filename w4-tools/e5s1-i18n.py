#!/usr/bin/env python3
"""E5 子批 1：把 36 条新静态串补进 console/theme/jarvis-i18n.js 的 DICT。"""
from pathlib import Path

JS = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5/console/theme/jarvis-i18n.js")
NEW = {
    "Bot 新名字": "New Bot name",
    "★ 已收藏": "★ Favorited",
    "侧栏排序": "Sidebar sort",
    "侧栏颜色": "Sidebar color",
    "先写分组名字。": "Name the group first.",
    "全部折叠": "Collapse all",
    "冰川蓝": "Glacier blue",
    "分组名字不能为空。": "Group name cannot be empty.",
    "分组新名字": "New group name",
    "分组颜色": "Group color",
    "分组颜色（仅本机）": "Group color (this device only)",
    "创建": "Create",
    "双击改名": "Double-click to rename",
    "取消置底": "Unpin from bottom",
    "只看收藏": "Favorites only",
    "定位": "Locate",
    "定位当前 Bot": "Locate current Bot",
    "已隐藏（仅本机）": "Hidden (this device only)",
    "底": "Bottom",
    "折叠全部分组": "Collapse all groups",
    "拖动调整侧栏宽度": "Drag to resize sidebar",
    "拖动调整侧栏宽度（仅本机记忆）": "Drag to resize sidebar (remembered on this device only)",
    "暖白": "Warm white",
    "有新消息（本机按上次打开时间计，未读数未接后端）": "New messages (counted locally from last open; unread count is not connected to the backend)",
    "有未确认通知": "Unacknowledged notifications",
    "未接入：后端暂无消息删除端点": "Not connected: no message-delete endpoint on the backend",
    "未接入：后端暂无消息编辑端点": "Not connected: no message-edit endpoint on the backend",
    "看全部消息": "Show all messages",
    "离线": "Offline",
    "置底": "Pin to bottom",
    "置底到侧栏底部": "Pin to sidebar bottom",
    "置顶优先": "Pinned first",
    "藏": "Hide",
    "隐藏此 Bot（仅本机）": "Hide this Bot (this device only)",
    "隐藏（仅本机）": "Hide (this device only)",
    "默认": "Default",
}
t = JS.read_text(encoding="utf-8")
for k in NEW:
    assert f'"{k}"' not in t, f"已存在：{k}"
anchor = '    "数据导出（392）": "Data export (392)",\n'
assert t.count(anchor) == 1
block = "".join(f'    "{k}": "{v}",\n' for k, v in NEW.items())
t = t.replace(anchor, anchor + '    /* ---- E5 子批 1（401–425） ---- */\n' + block)
JS.write_text(t, encoding="utf-8")
print(f"DICT +{len(NEW)}")
