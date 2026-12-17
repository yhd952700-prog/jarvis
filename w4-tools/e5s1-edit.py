#!/usr/bin/env python3
"""E5 子批 1（401-425）编辑脚本：Workbench.tsx + styles.css + e5store 补 lastSeen。"""
import sys
from pathlib import Path

ROOT = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5")
WB = ROOT / "console-src/src/pages/Workbench.tsx"
CSS = ROOT / "console-src/src/styles.css"
E5 = ROOT / "console-src/src/lib/e5store.ts"

def rep(path, old, new, count=1):
    t = path.read_text(encoding="utf-8")
    n = t.count(old)
    assert n == count, f"{path.name}: 命中 {n} 次（期望 {count}）：{old[:90]!r}"
    path.write_text(t.replace(old, new), encoding="utf-8")
    print(f"OK {path.name}: {old[:60]!r}")

# ---- e5store：补 lastSeen（406 未读数口径） ----
rep(E5, """  deactivatedBots(): string[] { return read("bot.deactivated", [] as string[]); },""",
"""  deactivatedBots(): string[] { return read("bot.deactivated", [] as string[]); },
  lastSeen(botId: string): number { return read(`bot.lastSeen.${botId}`, 0); },
  setLastSeen(botId: string, v: number) { write(`bot.lastSeen.${botId}`, v); },""")

# ---- Workbench.tsx ----
wb = WB.read_text(encoding="utf-8")

rep(WB, 'import {e4store} from "../lib/e4store";',
    'import {e4store} from "../lib/e4store";\nimport {e5store} from "../lib/e5store";')

rep(WB, 'type Msg={role:string;text:string;time?:string;approval?:any;incomplete?:boolean;attachment?:{name:string;path:string}};',
    'type Msg={role:string;text:string;time?:string;created?:number;approval?:any;incomplete?:boolean;attachment?:{name:string;path:string}};')

rep(WB, 'return h.filter((m:any)=>(m.content||m.text)).map((m:any)=>({role:m.role==="user"?"user":"bot",text:m.content||m.text||"",time:m.created_at?new Date(m.created_at*1000).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"}):""}))}',
    'return h.filter((m:any)=>(m.content||m.text)).map((m:any)=>({role:m.role==="user"?"user":"bot",text:m.content||m.text||"",time:m.created_at?new Date(m.created_at*1000).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"}):"",created:m.created_at||0}))}')

# E5 state：插在 templates state 之后
rep(WB, 'const[templates,setTemplates]=useState<any[]>(()=>e4store.botTemplates());',
    '''const[templates,setTemplates]=useState<any[]>(()=>e4store.botTemplates());
 /* E5 子批 1（401–425）：侧栏细节与消息细节（e5store，仅本机；后端接线见 NOTES）。 */
 const[railWidth,setRailWidth]=useState(()=>e5store.railWidth);
 const[railTint,setRailTint]=useState(()=>e5store.railTint);
 const[sortMode,setSortMode]=useState(()=>e5store.sortMode);
 const[groupColors,setGroupColors]=useState<Record<string,string>>({});
 const[hiddenIds,setHiddenIds]=useState<string[]>(()=>e5store.hiddenBots());
 const[bottomIds,setBottomIds]=useState<string[]>(()=>e5store.bottomBots());
 const[groupRenameId,setGroupRenameId]=useState("");const[groupRenameVal,setGroupRenameVal]=useState("");
 const[newGroupName,setNewGroupName]=useState("");const[newGroupOpen,setNewGroupOpen]=useState(false);
 const[notifDot,setNotifDot]=useState(0);
 const[rowRenameId,setRowRenameId]=useState("");const[rowRenameVal,setRowRenameVal]=useState("");
 const[favIds,setFavIds]=useState<string[]>(()=>e5store.favMsgs(sessionId));
 const[showFavOnly,setShowFavOnly]=useState(false);
 const[copiedIdx,setCopiedIdx]=useState(-1);
 const[unreadMap,setUnreadMap]=useState<Record<string,number>>({});
 const selIdRef=useRef<string|null>(null);''')

# selectBot：记 lastSeen + 清未读
rep(WB, 'function selectBot(bot:any){if(suppressClickRef.current)return;',
    'function selectBot(bot:any){if(suppressClickRef.current)return;selIdRef.current=bot.id;e5store.setLastSeen(bot.id,Date.now());setUnreadMap(o=>{const n={...o};delete n[bot.id];return n});')
rep(WB, 'function goHome(){setSelId(null);setAgentId(null);setDetailOpen(false)}',
    'function goHome(){selIdRef.current=null;setSelId(null);setAgentId(null);setDetailOpen(false)}\n function cycleBot(d:number){const list=sorted;if(!list.length)return;const i=list.findIndex((b:any)=>b.id===selId);selectBot(list[(i+d+list.length)%list.length])}')

# loadBots：算未读（last_message 新于上次打开时间，且不是当前 Bot）
rep(WB, 'const allBots=d.bots||[];setBots(allBots.filter((b:any)=>!b.hidden));if(!qq)setArchived(allBots.filter((b:any)=>b.hidden))}catch{setBots([])}}',
    'const allBots=d.bots||[];setBots(allBots.filter((b:any)=>!b.hidden));if(!qq)setArchived(allBots.filter((b:any)=>b.hidden));const um:Record<string,number>={};allBots.forEach((b:any)=>{const lm=b.last_message?.created_at;if(lm&&lm*1000>e5store.lastSeen(b.id)&&b.id!==selIdRef.current)um[b.id]=1});setUnreadMap(um)}catch{setBots([])}}')

# 挂载 effect：侧栏通知点（415）
rep(WB, 'loadBots();loadGroups();loadModels();loadPending();',
    'loadBots();loadGroups();loadModels();loadPending();api("/v1/a2a/notifications?only_unacked=true").then((d:any)=>{const items=(d as any)?.notifications||(Array.isArray(d)?d:[]);setNotifDot(items.length)}).catch(()=>{});')

# 切 Bot effect：重读收藏
rep(WB, 'useEffect(()=>{histRef.current={offset:0,hasMore:true,loading:false};setMsgs([]);setHistHasMore(true);setAgentId(selId);',
    'useEffect(()=>{histRef.current={offset:0,hasMore:true,loading:false};setMsgs([]);setHistHasMore(true);setAgentId(selId);setFavIds(e5store.favMsgs(sessionId));setShowFavOnly(false);')

# 快捷键：Ctrl/Cmd+数字切 Bot（414）+ Alt+上下切换
rep(WB, 'if(e.altKey&&(e.key==="n"||e.key==="N")){e.preventDefault();setNewOpen(true);return}',
    'if((e.ctrlKey||e.metaKey)&&/^[1-9]$/.test(e.key)){e.preventDefault();const b=sorted[Number(e.key)-1];if(b)selectBot(b);return}\n  if(e.altKey&&e.key==="ArrowDown"){e.preventDefault();cycleBot(1);return}\n  if(e.altKey&&e.key==="ArrowUp"){e.preventDefault();cycleBot(-1);return}\n  if(e.altKey&&(e.key==="n"||e.key==="N")){e.preventDefault();setNewOpen(true);return}')

# E5 助手函数：插在 highlight 定义之后
rep(WB, 'function highlight(text:string,q:string){if(!q)return text;const parts=text.split(q);return <>{parts.map((p:string,i:number)=><span key={i}>{p}{i<parts.length-1&&<mark>{q}</mark>}</span>)}</>}',
    '''function highlight(text:string,q:string){if(!q)return text;const parts=text.split(q);return <>{parts.map((p:string,i:number)=><span key={i}>{p}{i<parts.length-1&&<mark>{q}</mark>}</span>)}</>}
 /* E5 子批 1 助手函数（401–425）。 */
 function msgKey(m:Msg){return `${m.created||0}:${(m.text||"").slice(0,60)}`}
 function toggleFav(m:Msg){const k=msgKey(m);setFavIds(f=>{const n=f.includes(k)?f.filter(x=>x!==k):[...f,k];e5store.setFavMsgs(sessionRef.current,n);return n})}
 async function copyMsg(i:number,text:string){try{await navigator.clipboard.writeText(text)}catch{const ta=document.createElement("textarea");ta.value=text;document.body.appendChild(ta);ta.select();try{document.execCommand("copy")}catch{}ta.remove()}setCopiedIdx(i);setTimeout(()=>setCopiedIdx(c=>c===i?-1:c),1500)}
 function collapseAll(){const n:Record<string,boolean>={};groups.forEach((g:any)=>{n[g.id]=true});setFolded(n);groups.forEach((g:any)=>{api(`/v1/workbench/groups/${g.id}`,{method:"PATCH",body:JSON.stringify({folded:true})}).catch(()=>{})})}
 async function createGroup(){const name=newGroupName.trim();if(!name){setErr("先写分组名字。");return}try{await api("/v1/workbench/groups",{method:"POST",body:JSON.stringify({name})});setNewGroupName("");setNewGroupOpen(false);await loadGroups()}catch(e:any){setErr(e.message)}}
 async function saveGroupRename(){if(!groupRenameId)return;const name=groupRenameVal.trim();if(!name){setErr("分组名字不能为空。");return}try{await api(`/v1/workbench/groups/${groupRenameId}`,{method:"PATCH",body:JSON.stringify({name})});setGroupRenameId("");await loadGroups()}catch(e:any){setErr(e.message)}}
 async function saveRowRename(){if(!rowRenameId)return;const name=rowRenameVal.trim();if(!name){setErr("名字不能为空。");return}try{await api(`/v1/workbench/bots/${rowRenameId}`,{method:"PATCH",body:JSON.stringify({name})});setRowRenameId("");await loadBots()}catch(e:any){setErr(e.message)}}
 function locateSel(){try{document.querySelector(".wb-bot.wb-active")?.scrollIntoView({block:"nearest"})}catch{}}
 function hideBot(id:string){const n=[...hiddenIds,id];e5store.setHiddenBots(n);setHiddenIds(n);if(id===selId)goHome()}
 function restoreHidden(id:string){const n=hiddenIds.filter(x=>x!==id);e5store.setHiddenBots(n);setHiddenIds(n)}
 function toggleBottom(id:string){const n=bottomIds.includes(id)?bottomIds.filter(x=>x!==id):[...bottomIds,id];e5store.setBottomBots(n);setBottomIds(n)}
 const railWidthRef=useRef(railWidth);railWidthRef.current=railWidth;
 function startRailResize(e:any){e.preventDefault();const x0=e.clientX;const w0=railWidthRef.current;const mv=(ev:PointerEvent)=>{const w=Math.min(480,Math.max(200,w0+ev.clientX-x0));railWidthRef.current=w;setRailWidth(w)};const up=()=>{removeEventListener("pointermove",mv);removeEventListener("pointerup",up);e5store.setRailWidth(railWidthRef.current)};addEventListener("pointermove",mv);addEventListener("pointerup",up)}''')

# visible：排除隐藏与置底；sorted：按 sortMode 排序
rep(WB, 'const visible=bots.filter((b:any)=>!q.trim()||(b.name||"").toLowerCase().includes(q.trim().toLowerCase())||(b.job||"").toLowerCase().includes(q.trim().toLowerCase())||(b.brief||"").toLowerCase().includes(q.trim().toLowerCase()));',
    'const visible=bots.filter((b:any)=>!hiddenIds.includes(b.id)&&!bottomIds.includes(b.id)&&(!q.trim()||(b.name||"").toLowerCase().includes(q.trim().toLowerCase())||(b.job||"").toLowerCase().includes(q.trim().toLowerCase())||(b.brief||"").toLowerCase().includes(q.trim().toLowerCase())));')
rep(WB, 'const sorted=[...visible].sort((a:any,b:any)=>Number(!!b.pinned)-Number(!!a.pinned));',
    'const sorted=[...visible].sort((a:any,b:any)=>{if(sortMode==="名称")return String(a.name||"").localeCompare(String(b.name||""),"zh");if(sortMode==="最近使用"){const ra=recentIds.indexOf(a.id);const rb=recentIds.indexOf(b.id);return (ra<0?99:ra)-(rb<0?99:rb)}return Number(!!b.pinned)-Number(!!a.pinned)});')

# shownMsgs：收藏过滤
rep(WB, 'const shownMsgs=chatSearchQ?msgs.filter((m:Msg)=>m.text.includes(chatSearchQ)):msgs;',
    'const shownMsgs=(showFavOnly?msgs.filter((m:Msg)=>favIds.includes(msgKey(m))):msgs).filter((m:Msg)=>!chatSearchQ||m.text.includes(chatSearchQ));')

# botRow：改名行内编辑 + 在线文字 + 未读角标 + 隐藏/置底迷你钮 + 双击改名
old_row = 'function botRow(b:any){const lm=b.last_message;return <button key={b.id} className={"wb-bot-row wb-bot"+(b.id===selId?" wb-active":"")+(dragId===b.id?" wb-dragging":"")+(dropKey==="before:"+b.id?" wb-drop-before":"")} draggable={!q.trim()} onDragStart={e=>onRowDragStart(e,b)} onDragEnd={onRowDragEnd} onDragOver={e=>onRowDragOver(e,b)} onDrop={e=>onDropBefore(e,b)} onClick={()=>selectBot(b)}><span className="wb-dot"/><span className={"wb-bot-status"+(statusOf(b).green?" wb-bot-status-on":"")} title={statusOf(b).label} aria-label="Bot 状态灯"/><BotAvatar color={b.color} shape={b.shape} size={36} url={b.avatar_url}/><span className="wb-bot-row-main"><span className="wb-bot-row-name">{b.pinned?"★ ":""}{b.name||"Bot"}</span>{lm?<span className="wb-bot-row-preview wb-ellipsis">{lm.role==="user"?"我：":""}{lm.text}{lm.truncated?"…":""}</span>:<span className="wb-bot-row-preview wb-ellipsis">还没有消息</span>}</span></button>}'
new_row = '''function botRow(b:any){const lm=b.last_message;if(rowRenameId===b.id)return <div key={b.id} className="wb-bot-row wb-bot-rename"><input aria-label="Bot 新名字" value={rowRenameVal} maxLength={64} onChange={e=>setRowRenameVal(e.target.value)} onKeyDown={e=>{if(e.key==="Enter")saveRowRename();if(e.key==="Escape")setRowRenameId("")}} autoFocus/><button className="wb-primary-btn" onClick={saveRowRename}>保存</button><button className="wb-quiet-btn" onClick={()=>setRowRenameId("")}>取消</button></div>;return <button key={b.id} className={"wb-bot-row wb-bot"+(b.id===selId?" wb-active":"")+(dragId===b.id?" wb-dragging":"")+(dropKey==="before:"+b.id?" wb-drop-before":"")} draggable={!q.trim()} onDragStart={e=>onRowDragStart(e,b)} onDragEnd={onRowDragEnd} onDragOver={e=>onRowDragOver(e,b)} onDrop={e=>onDropBefore(e,b)} onClick={()=>selectBot(b)} onDoubleClick={()=>{setRowRenameId(b.id);setRowRenameVal(b.name||"")}} title="双击改名"><span className="wb-dot"/><span className={"wb-bot-status"+(statusOf(b).green?" wb-bot-status-on":"")} title={statusOf(b).label} aria-label="Bot 状态灯"/><span className="wb-bot-online" title={statusOf(b).label}>{statusOf(b).green?"在线":"离线"}</span><BotAvatar color={b.color} shape={b.shape} size={36} url={b.avatar_url}/><span className="wb-bot-row-main"><span className="wb-bot-row-name">{b.pinned?"★ ":""}{b.name||"Bot"}</span>{lm?<span className="wb-bot-row-preview wb-ellipsis">{lm.role==="user"?"我：":""}{lm.text}{lm.truncated?"…":""}</span>:<span className="wb-bot-row-preview wb-ellipsis">还没有消息</span>}</span>{unreadMap[b.id]?<span className="wb-unread-badge" title="有新消息（本机按上次打开时间计，未读数未接后端）">{unreadMap[b.id]}</span>:null}<span className="wb-row-mini" role="button" title="隐藏此 Bot（仅本机）" onClick={e=>{e.stopPropagation();hideBot(b.id)}}>藏</span><span className="wb-row-mini" role="button" title={bottomIds.includes(b.id)?"取消置底":"置底到侧栏底部"} onClick={e=>{e.stopPropagation();toggleBottom(b.id)}}>底</span></button>}'''
rep(WB, old_row, new_row)

# shell：侧栏颜色主题类
rep(WB, 'return <div className={"wb-shell"+(collapsed?" wb-rail-collapsed":"")+(fullscreen?" wb-shell-fullscreen":"")+(miniMode?" wb-mini":"")}>',
    'return <div className={"wb-shell"+(collapsed?" wb-rail-collapsed":"")+(fullscreen?" wb-shell-fullscreen":"")+(miniMode?" wb-mini":"")+(railTint==="暖白"?" wb-rail-tint-warm":railTint==="冰川蓝"?" wb-rail-tint-blue":"")}>')

# aside：宽度 + 拖拽手柄
rep(WB, '<aside className={"wb-rail"+(drawerOpen?" wb-rail-open":"")}><div className="wb-rail-top">',
    '<aside className={"wb-rail"+(drawerOpen?" wb-rail-open":"")} style={collapsed?undefined:{width:railWidth}}><div className="wb-rail-resize" role="separator" aria-label="拖动调整侧栏宽度" title="拖动调整侧栏宽度（仅本机记忆）" onPointerDown={startRailResize}/><div className="wb-rail-top">')

# rail-top：排序/全部折叠/新建分组/通知点/定位 + 侧栏颜色 + 新建分组行
rep(WB, 'placeholder="搜索 Bot…"/></div>',
    '''placeholder="搜索 Bot…"/><div className="wb-rail-tools"><select aria-label="侧栏排序" value={sortMode} onChange={e=>{setSortMode(e.target.value);e5store.setSortMode(e.target.value)}}><option>置顶优先</option><option>最近使用</option><option>名称</option></select><button className="wb-quiet-btn" onClick={collapseAll} title="折叠全部分组">全部折叠</button><button className="wb-quiet-btn" onClick={()=>setNewGroupOpen(o=>!o)}>新建分组</button>{notifDot>0&&<span className="wb-rail-notif-dot" title="有未确认通知">● {notifDot}</span>}<button className="wb-quiet-btn" onClick={locateSel} title="定位当前 Bot">定位</button></div><div className="wb-rail-tools"><span className="a3-sub">侧栏颜色</span>{["默认","暖白","冰川蓝"].map(t=><button key={t} className={"wb-quiet-btn"+(railTint===t?" wb-pick-on":"")} onClick={()=>{setRailTint(t);e5store.setRailTint(t)}}>{t}</button>)}</div>{newGroupOpen&&<div className="wb-rail-tools"><input aria-label="新分组名字" value={newGroupName} onChange={e=>setNewGroupName(e.target.value)} placeholder="新分组名字" maxLength={64}/><button className="wb-primary-btn" onClick={createGroup}>创建</button></div>}</div>''')

# 分组头：颜色点 + 改名
rep(WB, 'onClick={()=>toggleFold(g)}>{folded[g.id]?"▸":"▾"} {g.name}</button>{!folded[g.id]&&rows.map(botRow)}</div>})}',
    '''onClick={()=>toggleFold(g)}>{folded[g.id]?"▸":"▾"} {g.name}</button><span className="wb-group-tools"><span className="wb-group-color" style={{background:groupColors[g.id]||e5store.groupColor(g.id)||"#e8821e"}} title="分组颜色（仅本机）"/>{["#e8821e","#2f6fd0","#3d9b4f"].map(c=><button key={c} className="wb-group-color-pick" style={{background:c}} aria-label={"分组颜色 "+c} title="分组颜色（仅本机）" onClick={()=>{setGroupColors(o=>({...o,[g.id]:c}));e5store.setGroupColor(g.id,c)}}/>)}{groupRenameId===g.id?<span><input aria-label="分组新名字" value={groupRenameVal} onChange={e=>setGroupRenameVal(e.target.value)} maxLength={64}/><button className="wb-primary-btn" onClick={saveGroupRename}>保存</button></span>:<button className="wb-quiet-btn" onClick={()=>{setGroupRenameId(g.id);setGroupRenameVal(g.name)}}>改名</button>}</span>{!folded[g.id]&&rows.map(botRow)}</div>})}''')

# 已隐藏区：插在已归档区之前
rep(WB, '{archived.length>0&&<div className="wb-rail-section"><button className="wb-rail-section-head"',
    '{hiddenIds.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">已隐藏（仅本机）</div>{hiddenIds.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b?<div key={id} className="wb-arch-row"><span className="wb-ellipsis">{b.name||"Bot"}</span><button className="wb-quiet-btn" onClick={()=>restoreHidden(id)}>恢复</button></div>:null})}</div>}\n    {archived.length>0&&<div className="wb-rail-section"><button className="wb-rail-section-head"')

# 置底区：插在 rail-scroll 结束、spaces 之前
rep(WB, '   </div>\n   <div className="wb-spaces">',
    '   </div>\n   {bottomIds.length>0&&<div className="wb-rail-section wb-rail-bottom-pinned"><div className="wb-rail-section-head">置底</div>{bottomIds.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b?botRow(b):null})}</div>}\n   <div className="wb-spaces">')

# 详情页：隐藏 / 置底
rep(WB, '<button className="wb-quiet-btn" onClick={archiveBot}>归档</button><button className="wb-quiet-btn" onClick={()=>{setDeleteConfirm(true)}}>删除 Bot</button>',
    '<button className="wb-quiet-btn" onClick={archiveBot}>归档</button><button className="wb-quiet-btn" onClick={()=>hideBot(sel.id)}>隐藏（仅本机）</button><button className="wb-quiet-btn" onClick={()=>toggleBottom(sel.id)}>{bottomIds.includes(sel.id)?"取消置底":"置底"}</button><button className="wb-quiet-btn" onClick={()=>{setDeleteConfirm(true)}}>删除 Bot</button>')

# 聊天头：只看收藏
rep(WB, '<button className="wb-quiet-btn" onClick={togglePinSession}>',
    '<button className="wb-quiet-btn" onClick={()=>setShowFavOnly(o=>!o)}>{showFavOnly?"看全部消息":"只看收藏"}</button><button className="wb-quiet-btn" onClick={togglePinSession}>')

# 消息时间 title + 操作：复制/收藏/删除/编辑（未接入）
rep(WB, '<span className="wb-msg-time">{m.time||""}</span></div><div className="wb-msg-actions"><button className="wb-quiet-btn" onClick={()=>setQuote({author:m.role==="user"?"我":"贾维斯",text:m.text})}>引用</button><button className="wb-quiet-btn" disabled title="未接入：后端暂无消息撤回端点">撤回</button></div>',
    '<span className="wb-msg-time" title={m.created?new Date(m.created*1000).toLocaleString():""}>{m.time||""}</span></div><div className="wb-msg-actions"><button className="wb-quiet-btn" onClick={()=>setQuote({author:m.role==="user"?"我":"贾维斯",text:m.text})}>引用</button><button className="wb-quiet-btn" onClick={()=>copyMsg(i,m.text)}>{copiedIdx===i?"已复制":"复制"}</button><button className="wb-quiet-btn" onClick={()=>toggleFav(m)}>{favIds.includes(msgKey(m))?"★ 已收藏":"☆ 收藏"}</button><button className="wb-quiet-btn" disabled title="未接入：后端暂无消息删除端点">删除</button><button className="wb-quiet-btn" disabled title="未接入：后端暂无消息编辑端点">编辑</button><button className="wb-quiet-btn" disabled title="未接入：后端暂无消息撤回端点">撤回</button></div>')

# ---- styles.css ----
rep(CSS, """.wb-rail {
  width: 200px; flex: none; display: flex; flex-direction: column;
  justify-content: space-between; padding: 16px 10px;
  background: var(--os-panel); border-right: 1px solid var(--os-border);
}""",
""".wb-rail {
  width: 200px; flex: none; display: flex; flex-direction: column;
  justify-content: space-between; padding: 16px 10px; position: relative;
  transition: width .25s ease;
  background: var(--os-panel); border-right: 1px solid var(--os-border);
}""")

css_add = """
/* E5 子批 1（401–425） */
.wb-rail-resize{position:absolute;top:0;right:0;width:6px;height:100%;cursor:ew-resize;z-index:5}
.wb-rail-tint-warm .wb-rail{background:#fff8f0}
.wb-rail-tint-blue .wb-rail{background:#f0f7fc}
.wb-rail-tools{display:flex;gap:6px;align-items:center;flex-wrap:wrap;padding:6px 10px}
.wb-rail-tools select{max-width:110px}
.wb-rail-notif-dot{color:#b3261e;font-size:12px}
.wb-unread-badge{background:#b3261e;color:#fff;border-radius:10px;min-width:18px;height:18px;font-size:11px;display:inline-flex;align-items:center;justify-content:center;padding:0 4px;flex:none}
.wb-bot-online{font-size:11px;color:var(--jarvis-ink-2);flex:none}
.wb-row-mini{font-size:11px;color:var(--jarvis-ink-2);padding:2px 4px;cursor:pointer;flex:none}
.wb-group-tools{display:flex;gap:4px;align-items:center;padding:2px 10px;flex-wrap:wrap}
.wb-group-color{width:12px;height:12px;border-radius:50%;display:inline-block;flex:none}
.wb-group-color-pick{width:14px;height:14px;border-radius:50%;border:1px solid var(--jarvis-line);padding:0;cursor:pointer}
.wb-rail-bottom-pinned{border-top:1px solid var(--jarvis-line)}
.wb-bot-rename{display:flex;gap:6px;padding:6px}
.wb-bot-rename input{flex:1;min-width:0}
"""
t = CSS.read_text(encoding="utf-8")
assert "E5 子批 1" not in t
CSS.write_text(t + css_add, encoding="utf-8")
print("OK styles.css: appended E5 s1")

print("E5S1 EDIT DONE")
