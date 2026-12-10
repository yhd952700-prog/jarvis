#!/usr/bin/env python3
"""E5 s1 fix (walk7 4 FAIL 根因修)：401 搜索漏区段 + loadBots 瞬时失败清空列表、
422 复制等剪贴板才变态、406 未读随列表清空一起丢。精确替换，断言各 1 处。"""
import sys
from pathlib import Path

P = Path('/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5/console-src/src/pages/Workbench.tsx')
t = P.read_text()
orig = t

def rep(old, new, n=1):
    global t
    c = t.count(old)
    assert c == n, f'expected {n} occurrence(s), got {c}: {old[:90]!r}'
    t = t.replace(old, new)

# --- Fix 1：loadBots 瞬时失败绝不清空列表，3 秒后重试一次 ---
rep(
 'async function loadBots(){try{const qq=qRef.current.trim();const d:any=await api(qq?"/v1/workbench/bots?q="+encodeURIComponent(qq):"/v1/workbench/bots");const allBots=d.bots||[];setBots(allBots.filter((b:any)=>!b.hidden));if(!qq)setArchived(allBots.filter((b:any)=>b.hidden));const um:Record<string,number>={};allBots.forEach((b:any)=>{const lm=b.last_message?.created_at;if(lm&&lm*1000>e5store.lastSeen(b.id)&&b.id!==selIdRef.current)um[b.id]=1});setUnreadMap(um)}catch{setBots([])}}',
 'async function loadBots(allowRetry=true){try{const qq=qRef.current.trim();const d:any=await api(qq?"/v1/workbench/bots?q="+encodeURIComponent(qq):"/v1/workbench/bots");const allBots=d.bots||[];setBots(allBots.filter((b:any)=>!b.hidden));if(!qq)setArchived(allBots.filter((b:any)=>b.hidden));const um:Record<string,number>={};allBots.forEach((b:any)=>{const lm=b.last_message?.created_at;if(lm&&lm*1000>e5store.lastSeen(b.id)&&b.id!==selIdRef.current)um[b.id]=1});setUnreadMap(um)}catch{/* E5 s1 修（walk7：401/406）：高负载下一次瞬时失败（503/超时）绝不清空侧栏——保持旧列表与旧未读角标，3 秒后重试一次；不再重试，避免死循环。 */if(allowRetry)setTimeout(()=>{loadBots(false)},3000)}}',
)

# --- Fix 2：copyMsg 先变态再写剪贴板（剪贴板权限挂起也不卡 UI） ---
rep(
 'async function copyMsg(i:number,text:string){try{await navigator.clipboard.writeText(text)}catch{const ta=document.createElement("textarea");ta.value=text;document.body.appendChild(ta);ta.select();try{document.execCommand("copy")}catch{}ta.remove()}setCopiedIdx(i);setTimeout(()=>setCopiedIdx(c=>c===i?-1:c),1500)}',
 'async function copyMsg(i:number,text:string){setCopiedIdx(i);setTimeout(()=>setCopiedIdx(c=>c===i?-1:c),1500);try{await navigator.clipboard.writeText(text)}catch{const ta=document.createElement("textarea");ta.value=text;document.body.appendChild(ta);ta.select();try{document.execCommand("copy")}catch{}ta.remove()}}',
)

# --- Fix 3：搜索谓词抽为 matchQ，供主列表与各辅助区段共用 ---
rep(
 'const visible=bots.filter((b:any)=>!hiddenIds.includes(b.id)&&!bottomIds.includes(b.id)&&(!q.trim()||(b.name||"").toLowerCase().includes(q.trim().toLowerCase())||(b.job||"").toLowerCase().includes(q.trim().toLowerCase())||(b.brief||"").toLowerCase().includes(q.trim().toLowerCase())));',
 'const qNeedle=q.trim().toLowerCase();function matchQ(b:any){return !qNeedle||(b.name||"").toLowerCase().includes(qNeedle)||(b.job||"").toLowerCase().includes(qNeedle)||(b.brief||"").toLowerCase().includes(qNeedle)}\n const visible=bots.filter((b:any)=>!hiddenIds.includes(b.id)&&!bottomIds.includes(b.id)&&matchQ(b));',
)

# --- Fix 3a：最近使用区段按搜索过滤（先算出匹配行） ---
rep(
 'const ungrouped=sorted.filter((b:any)=>!b.group_id);',
 'const ungrouped=sorted.filter((b:any)=>!b.group_id);\n const recentVisible=recentIds.filter((id:string)=>{const b=bots.find((x:any)=>x.id===id);return !!b&&!hiddenIds.includes(id)&&!bottomIds.includes(id)&&matchQ(b)});',
)
rep(
 '{recentIds.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">最近使用</div>{recentIds.filter((id:string)=>!hiddenIds.includes(id)&&!bottomIds.includes(id)).map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b?botRow(b):null})}</div>}',
 '{recentVisible.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">最近使用</div>{recentVisible.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b?botRow(b):null})}</div>}',
)

# --- Fix 3b：置顶对话区段按搜索过滤 ---
rep(
 '{pinnedSess.map((s:string)=>{const bid=s.startsWith("workbench-")?s.slice(10):"";const b=bots.find((x:any)=>x.id===bid);if(b&&(hiddenIds.includes(b.id)||bottomIds.includes(b.id)))return null;',
 '{pinnedSess.map((s:string)=>{const bid=s.startsWith("workbench-")?s.slice(10):"";const b=bots.find((x:any)=>x.id===bid);if(qNeedle&&(!b||!matchQ(b)))return null;if(b&&(hiddenIds.includes(b.id)||bottomIds.includes(b.id)))return null;',
)

# --- Fix 3c：已隐藏区段按搜索过滤 ---
rep(
 '{hiddenIds.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b?<div key={id} className="wb-arch-row">',
 '{hiddenIds.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b&&matchQ(b)?<div key={id} className="wb-arch-row">',
)

# --- Fix 3d：置底区段按搜索过滤 ---
rep(
 '{bottomIds.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b?botRow(b):null})}</div>}',
 '{bottomIds.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b&&matchQ(b)?botRow(b):null})}</div>}',
)

# --- Fix 3e：已归档区段按搜索过滤 ---
rep(
 '{!archFold&&archived.map((b:any)=><div key={b.id} className="wb-arch-row">',
 '{!archFold&&archived.filter((b:any)=>matchQ(b)).map((b:any)=><div key={b.id} className="wb-arch-row">',
)

assert t != orig
P.write_text(t)
print('OK: 7 replacements applied')
