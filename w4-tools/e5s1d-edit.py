#!/usr/bin/env python3
"""E5 子批 1 走查修真缺陷：402 max-width 压住内联宽 / 414 快捷键闭包过期 /
421 乐观消息无时间戳。"""
from pathlib import Path

ROOT = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5")
WB = ROOT / "console-src/src/pages/Workbench.tsx"

def rep(path, old, new, count=1):
    t = path.read_text(encoding="utf-8")
    n = t.count(old)
    assert n == count, f"{path.name}: 命中 {n} 次（期望 {count}）：{old[:100]!r}"
    path.write_text(t.replace(old, new), encoding="utf-8")
    print(f"OK {path.name}: {old[:70]!r}")

# --- 402：内联宽须同时盖住 CSS 的 min/max-width（320px 上限） ---
rep(WB, 'style={collapsed?undefined:{width:railWidth}}',
    'style={collapsed?undefined:{width:railWidth,minWidth:railWidth,maxWidth:railWidth}}')

# --- 414：快捷键闭包过期——sorted/selId 用 ref 读最新值 ---
rep(WB, 'const selIdRef=useRef<string|null>(null);',
    'const selIdRef=useRef<string|null>(null);\n const sortedRef=useRef<any[]>([]);')
rep(WB, 'function cycleBot(d:number){const list=sorted;if(!list.length)return;const i=list.findIndex((b:any)=>b.id===selId);selectBot(list[(i+d+list.length)%list.length])}',
    'function cycleBot(d:number){const list=sortedRef.current;if(!list.length)return;const i=list.findIndex((b:any)=>b.id===selIdRef.current);selectBot(list[(i+d+list.length)%list.length])}')
rep(WB, 'const b=sorted[Number(e.key)-1];if(b)selectBot(b);return}',
    'const b=sortedRef.current[Number(e.key)-1];if(b)selectBot(b);return}')
rep(WB, 'const ungrouped=sorted.filter((b:any)=>!b.group_id);',
    'sortedRef.current=sorted;\n const ungrouped=sorted.filter((b:any)=>!b.group_id);')

# --- 421：乐观消息补时间戳（msgNow 助手 + 全部追加点） ---
rep(WB, 'type Msg={role:string;text:string;time?:string;created?:number;approval?:any;incomplete?:boolean;attachment?:{name:string;path:string}};',
    'function msgNow(){const t=Math.floor(Date.now()/1000);return{time:new Date(t*1000).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"}),created:t}}\ntype Msg={role:string;text:string;time?:string;created?:number;approval?:any;incomplete?:boolean;attachment?:{name:string;path:string}};')
rep(WB, 'if(!lastUserIdx||!sameUser)extra.push({role:"user",text:rec.text});',
    'if(!lastUserIdx||!sameUser)extra.push({role:"user",text:rec.text,...msgNow()});')
rep(WB, 'extra.push({role:"bot",text:"（上一条回复中断，未完成——原消息已放回输入框，点发送可重发。）",incomplete:true});',
    'extra.push({role:"bot",text:"（上一条回复中断，未完成——原消息已放回输入框，点发送可重发。）",incomplete:true,...msgNow()});')
rep(WB, 'setMsgs(m=>[...m,{role:"user",text:r.user},{role:"bot",text:r.receipt}])',
    'setMsgs(m=>[...m,{role:"user",text:r.user,...msgNow()},{role:"bot",text:r.receipt,...msgNow()}])')
rep(WB, 'setMsgs(m=>[...m,{role:"user",text,attachment:att||undefined}]);',
    'setMsgs(m=>[...m,{role:"user",text,attachment:att||undefined,...msgNow()}]);')
rep(WB, 'setMsgs(m=>[...m,{role:"bot",text:receipt}]);',
    'setMsgs(m=>[...m,{role:"bot",text:receipt,...msgNow()}]);')
rep(WB, 'setMsgs(m=>[...m,{role:"bot",text:out||"已收到。"}]);',
    'setMsgs(m=>[...m,{role:"bot",text:out||"已收到。",...msgNow()}]);')
print("E5S1D EDIT DONE")
