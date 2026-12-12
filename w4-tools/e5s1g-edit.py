#!/usr/bin/env python3
"""E5 子批 1 走查修真缺陷：425 收藏刷新后丢失——msgKey 用乐观消息的客户端
created（发送时间），服务端把 user turn 的 created_at 记为提交完成时间
（回复流完时），刷新后同一条消息时间戳变了，键对不上，星标丢失。
修法：收藏键改按角色+全文（不依赖时间戳）；同文同角色的两条消息共用收藏态
（本机功能可接受的小代价，已在 NOTES 注明）。"""
from pathlib import Path

ROOT = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5")
WB = ROOT / "console-src/src/pages/Workbench.tsx"

def rep(path, old, new, count=1):
    t = path.read_text(encoding="utf-8")
    n = t.count(old)
    assert n == count, f"{path.name}: 命中 {n} 次（期望 {count}）：{old[:100]!r}"
    path.write_text(t.replace(old, new), encoding="utf-8")
    print(f"OK {path.name}: {old[:70]!r}")

rep(WB, 'function msgKey(m:Msg){return `${m.created||0}:${(m.text||"").slice(0,60)}`}',
    'function msgKey(m:Msg){return `${m.role||""}:${m.text||""}`}')
print("E5S1G EDIT DONE")
