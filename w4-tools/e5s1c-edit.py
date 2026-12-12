#!/usr/bin/env python3
"""E5 子批 1 补丁：最近使用 / 置顶对话区跳过已隐藏与置底的 Bot。"""
from pathlib import Path

ROOT = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5")
WB = ROOT / "console-src/src/pages/Workbench.tsx"

def rep(path, old, new, count=1):
    t = path.read_text(encoding="utf-8")
    n = t.count(old)
    assert n == count, f"{path.name}: 命中 {n} 次（期望 {count}）：{old[:90]!r}"
    path.write_text(t.replace(old, new), encoding="utf-8")
    print(f"OK {path.name}: {old[:60]!r}")

rep(WB, '{recentIds.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">最近使用</div>{recentIds.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b?botRow(b):null})}</div>}',
    '{recentIds.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">最近使用</div>{recentIds.filter((id:string)=>!hiddenIds.includes(id)&&!bottomIds.includes(id)).map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b?botRow(b):null})}</div>}')
rep(WB, '{pinnedSess.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">置顶对话</div>{pinnedSess.map((s:string)=>{const bid=s.startsWith("workbench-")?s.slice(10):"";const b=bots.find((x:any)=>x.id===bid);return <button key={s}',
    '{pinnedSess.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">置顶对话</div>{pinnedSess.map((s:string)=>{const bid=s.startsWith("workbench-")?s.slice(10):"";const b=bots.find((x:any)=>x.id===bid);if(b&&(hiddenIds.includes(b.id)||bottomIds.includes(b.id)))return null;return <button key={s}')
print("E5S1C EDIT DONE")
