#!/usr/bin/env python3
"""E5 s4-dict: Approvals.tsx 479/480/476 新串进 DICT。"""
import json
P = 'console/theme/jarvis-i18n.js'
s = open(P, encoding='utf-8').read()
entries = [
    ("审批声音", "Approval sound"),
    ("审批震动", "Approval vibration"),
    ("待批数新增时蜂鸣或震动提醒（仅本机）。", "Beep or vibrate when the pending count grows (this device only)."),
    ("审批提醒", "Approval reminders"),
    ("催办", "Nudge"),
    ("未接入：后端暂无审批催办端点", "Not connected: the backend has no approval-nudge endpoint"),
]
anchor = '    "删除未成功，请稍后再试。": "Delete failed. Please try again later.",\n'
assert s.count(anchor) == 1, f'anchor count {s.count(anchor)}'
block = ''.join('    ' + json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False) + ',\n' for k, v in entries)
s = s.replace(anchor, anchor + block)
open(P, 'w', encoding='utf-8').write(s)
print('DICT +', len(entries), 'entries')
