#!/usr/bin/env python3
"""E5 子批 1 补遗：413 置底 / 425 收藏在 UI 上补“仅本机”标注（模拟功能须明示）。"""
from pathlib import Path

ROOT = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5")
WB = ROOT / "console-src/src/pages/Workbench.tsx"

def rep(path, old, new, count=1):
    t = path.read_text(encoding="utf-8")
    n = t.count(old)
    assert n == count, f"{path.name}: 命中 {n} 次（期望 {count}）：{old[:100]!r}"
    path.write_text(t.replace(old, new), encoding="utf-8")
    print(f"OK {path.name}: {old[:70]!r}")

rep(WB, 'title={bottomIds.includes(b.id)?"取消置底":"置底到侧栏底部"}',
    'title={bottomIds.includes(b.id)?"取消置底（仅本机）":"置底到侧栏底部（仅本机）"}')
rep(WB, '<button className="wb-quiet-btn" onClick={()=>toggleFav(m)}>',
    '<button className="wb-quiet-btn" title="收藏仅保存在本机" onClick={()=>toggleFav(m)}>')
print("E5S1F EDIT DONE")
