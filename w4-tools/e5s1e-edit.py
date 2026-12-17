#!/usr/bin/env python3
"""E5 子批 1 走查修真缺陷：420 双击改名——首击选 Bot 会同步重排「最近使用」，
行在两次点击之间移位，第二击落在下一行 Bot 上，改名开错行。
修法：selectBot 里的最近使用重排延后 500ms（双击间隔内行不动）。"""
from pathlib import Path

ROOT = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5")
WB = ROOT / "console-src/src/pages/Workbench.tsx"

def rep(path, old, new, count=1):
    t = path.read_text(encoding="utf-8")
    n = t.count(old)
    assert n == count, f"{path.name}: 命中 {n} 次（期望 {count}）：{old[:100]!r}"
    path.write_text(t.replace(old, new), encoding="utf-8")
    print(f"OK {path.name}: {old[:70]!r}")

rep(WB, 'const sortedRef=useRef<any[]>([]);',
    'const sortedRef=useRef<any[]>([]);\n const recentTimerRef=useRef<any>(null);')
rep(WB, 'e4store.touchRecentBot(bot.id);setRecentIds(e4store.recentBots());',
    'if(recentTimerRef.current)clearTimeout(recentTimerRef.current);recentTimerRef.current=setTimeout(()=>{e4store.touchRecentBot(bot.id);setRecentIds(e4store.recentBots())},500);')
print("E5S1E EDIT DONE")
