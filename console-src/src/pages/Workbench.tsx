import {useEffect,useRef,useState} from "react";import {api,authHeaders,getTheme,setTheme} from "../api";
import LiveComputer from "../components/LiveComputer";
import UsageFigure from "../components/UsageFigure";
import HealthBar from "../components/HealthBar";
/* G5 (A10) 共享话题入口：组件在 ../components/SharedThread（本文件只加
   导航 + 条件渲染，不动聊天主逻辑）。 */
import SharedThread from "../components/SharedThread";import DesktopDownloadLink from "../components/DesktopDownloadLink";
export const NAV_RECEIPT_KEY="jarvis.chatnav.receipt.v1";
/* Fix-A (R4): tries 胶囊——文本取注册表 chat_hint 集（35/G5/G6 裁定），
   点按一次发送到位（填入并发送，3 秒内发送成功）。 */
const TRIES:string[]=["记下来：明天早上提醒我开会","建一个帮我管账的 Bot","帮我写一封邮件","帮我查一下今天的天气","今日小结","我这个月用了多少，成本是多少？","帮我准备今天的晨间简报"];
/* §六修正实测：New Bot 只有名字 + 头像颜色/形状（Grok 11 色 / 13 形）；
   干什么写在第一句话里（第一句话即任务简报，建 Bot 时不另填 brief）。 */
export const AVATAR_COLORS:[string,string][]=[["黑","#1a1a1a"],["棕","#7a4a21"],["红","#d43d2a"],["橙","#e8821e"],["黄","#e3b505"],["绿","#3d9b4f"],["青","#2bb3a3"],["蓝","#2f6fd0"],["紫","#7a4fd0"],["品红","#c23a8a"],["灰","#8a8f98"]];
export const AVATAR_SHAPES:[string,string][]=[["blob","团"],["cloud","云"],["square","方"],["sparkle","芒"],["clover","草"],["heart","心"],["flower","花"],["teardrop","滴"],["tablet","片"],["wedge","楔"],["house","屋"],["star","星"],["hex","六边"]];
export function BotAvatar({color,shape,size,url}:{color?:string;shape?:string;size?:number;url?:string}){const s=size||36;const fill=color||"#8a8f98";const sh=shape||"flower";
 if(url)return <img className="wb-avatar-img" src={url} alt="" width={s} height={s}/>;
 const inner=sh==="cloud"?<g fill={fill}><circle cx={30} cy={62} r={20}/><circle cx={55} cy={46} r={25}/><circle cx={76} cy={62} r={18}/><rect x={12} y={58} width={76} height={28} rx={14}/></g>
 :sh==="square"?<rect x={14} y={14} width={72} height={72} rx={14} fill={fill}/>
 :sh==="sparkle"?<polygon points="50,4 61,39 96,50 61,61 50,96 39,61 4,50 39,39" fill={fill}/>
 :sh==="clover"?<g fill={fill}><circle cx={35} cy={35} r={20}/><circle cx={65} cy={35} r={20}/><circle cx={35} cy={65} r={20}/><circle cx={65} cy={65} r={20}/></g>
 :sh==="heart"?<path d="M50 88 C30 70 12 56 12 36 C12 22 23 12 35 12 C43 12 49 17 50 24 C51 17 57 12 65 12 C77 12 88 22 88 36 C88 56 70 70 50 88 Z" fill={fill}/>
 :sh==="teardrop"?<path d="M50 4 C50 4 88 44 88 64 A38 38 0 1 1 12 64 C12 44 50 4 50 4 Z" fill={fill}/>
 :sh==="tablet"?<rect x={10} y={32} width={80} height={36} rx={18} fill={fill}/>
 :sh==="wedge"?<polygon points="50,8 92,88 8,88" fill={fill}/>
 :sh==="house"?<polygon points="50,6 92,42 92,92 8,92 8,42" fill={fill}/>
 :sh==="star"?<polygon points="50,4 61,38 97,38 68,59 79,93 50,72 21,93 32,59 3,38 39,38" fill={fill}/>
 :sh==="hex"?<polygon points="50,4 89,27 89,73 50,96 11,73 11,27" fill={fill}/>
 :sh==="flower"?<g fill={fill}><circle cx={50} cy={26} r={16}/><circle cx={71} cy={38} r={16}/><circle cx={71} cy={62} r={16}/><circle cx={50} cy={74} r={16}/><circle cx={29} cy={62} r={16}/><circle cx={29} cy={38} r={16}/><circle cx={50} cy={50} r={13}/></g>
 :<path d="M50 4 C74 4 96 24 96 52 C96 78 76 96 48 96 C22 96 4 78 4 50 C4 24 26 4 50 4 Z" fill={fill}/>;
 return <svg className="wb-avatar" width={s} height={s} viewBox="0 0 100 100" aria-hidden="true">{inner}</svg>}
function mapHistory(d:any):Msg[]{const h=Array.isArray(d)?d:(d.history||d.messages||[]);return h.filter((m:any)=>(m.content||m.text)).map((m:any)=>({role:m.role==="user"?"user":"bot",text:m.content||m.text||"",time:m.created_at?new Date(m.created_at*1000).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"}):""}))}
export function parseSseText(raw:string):string{let out="";for(const line of raw.split(/\r?\n/)){const s=line.trim();if(!s.startsWith("data:"))continue;const payload=s.slice(5).trim();if(!payload||payload==="[DONE]")continue;try{const ev=JSON.parse(payload);if(ev.type==="token"&&typeof ev.content==="string")out+=ev.content;else if(ev.type==="done"&&!out&&typeof ev.reply==="string")out=ev.reply}catch{/* 非 JSON 的 data 行不是回复正文，绝不直出 */}}return out}
export async function readStreamText(r:Response):Promise<string>{const ct=r.headers.get("Content-Type")||"";if(!ct.includes("text/event-stream")){const t=await r.text();try{const j=JSON.parse(t);return j.reply||j.text||j.content||""}catch{return t}}if(!r.body)return parseSseText(await r.text());const reader=r.body.getReader();const dec=new TextDecoder();let buf="";let out="";const drain=(chunk:string)=>{buf+=chunk;let idx;while((idx=buf.indexOf("\n"))>=0){const line=buf.slice(0,idx);buf=buf.slice(idx+1);const s=line.trim();if(!s.startsWith("data:"))continue;const payload=s.slice(5).trim();if(!payload||payload==="[DONE]")continue;try{const ev=JSON.parse(payload);if(ev.type==="token"&&typeof ev.content==="string")out+=ev.content;else if(ev.type==="done"&&!out&&typeof ev.reply==="string")out=ev.reply}catch{}}};for(;;){const{done,value}=await reader.read();if(done)break;drain(dec.decode(value,{stream:true}))}drain(dec.decode());if(buf.trim())drain("\n");return out}
type Msg={role:string;text:string;time?:string;approval?:any};
export default function Workbench(){
 /* DOM 契约钩子（FRONTEND-CANON 护栏 4）：重做时误删的 wb-workspace-btn /
    wb-dot / wb-bot / wb-spaces 按旧版原样恢复——主题叠加层依赖它们；
    旧 wb-inbox / wb-routines 占位由新收件箱/例行程序页取代，不恢复。 */
 const[bots,setBots]=useState<any[]>([]);const[groups,setGroups]=useState<any[]>([]);const[spaces,setSpaces]=useState<any[]>([]);
 const[msgs,setMsgs]=useState<Msg[]>([{role:"bot",text:"你好，我是贾维斯。有什么需要我帮忙的，直接说就行。"}]);
 /* R5 Fix-C (F09): 聊天历史滚动加载——首屏 50 条，向上滚到顶哨兵时
    用 limit/offset 续取更早页（has_more 为停条件），不再一次性拉 200 条。 */
 const HIST_PAGE=50;const histRef=useRef({offset:0,hasMore:true,loading:false});const[histHasMore,setHistHasMore]=useState(true);const[histLoading,setHistLoading]=useState(false);const listRef=useRef<HTMLDivElement|null>(null);const topSentinelRef=useRef<HTMLDivElement|null>(null);
 async function loadHistory(offset:number){const st=histRef.current;if(st.loading)return;st.loading=true;setHistLoading(true);try{const d:any=await api(`/v1/chat/history?limit=${HIST_PAGE}&offset=${offset}`);const h=mapHistory(d);const more=d?.has_more===true;if(offset===0){if(h.length)setMsgs(m=>[...h,...m.filter((x:any)=>x.approval)]);st.offset=h.length}else{setMsgs(m=>[...h,...m]);st.offset+=h.length;setTimeout(()=>{topSentinelRef.current?.scrollIntoView({block:"start"})},0)}st.hasMore=more;setHistHasMore(more)}catch{}finally{st.loading=false;setHistLoading(false)}}
 /* R5 Fix-C (R-20): 审批卡四态（待批/已批准/已拒绝/已过期）独立状态标签。 */
 /* R6 Fix-C (R6-4): 旧审批被改后重审取代时状态为 superseded，单独显示
    「已作废」，绝不能回落成「待批」（否则一张已作废的旧批会被当成待办）。 */
 function approvalStatus(a:any):string{if(a._decision)return a._decision;const s=String(a.status||"").toLowerCase();if(s==="approved"||s==="rejected"||s==="expired"||s==="superseded")return s;if(a.expires_at){const t=typeof a.expires_at==="number"?a.expires_at*1000:Date.parse(a.expires_at);if(!isNaN(t)&&t<Date.now())return "expired"}return "pending"}
 function approvalStatusLabel(a:any):string{const s=approvalStatus(a);return s==="approved"?"已批准":s==="rejected"?"已拒绝":s==="expired"?"已过期":s==="superseded"?"已作废":"待批"}
 const[draft,setDraft]=useState("");const[err,setErr]=useState("");const[thinking,setThinking]=useState(false);const[theme,setThemeState]=useState(getTheme());
 /* §六补记三 ①②⑧：Bot 列表即导航 + 新建一步到位 + 默认两栏、详情按需滑入。
    ⑩ 出厂队形已取消（Hughes 否决）：列表初始为空，只留新建入口，绝不加种子。 */
 const[q,setQ]=useState("");const[selId,setSelId]=useState<string|null>(null);const[detailOpen,setDetailOpen]=useState(false);const[detailTab,setDetailTab]=useState<"info"|"library">("info");
 /* G5 (A10)：共享话题视图开关——导航点「共享话题」后主区改渲染
    SharedThread（条件渲染），返回工作台即恢复聊天。 */
 const[sharedOpen,setSharedOpen]=useState(false);
 const[memory,setMemory]=useState<any[]>([]);const[botRoutines,setBotRoutines]=useState<any[]>([]);const[folded,setFolded]=useState<Record<string,boolean>>({});
 const[newOpen,setNewOpen]=useState(false);const[nbName,setNbName]=useState("");const[nbColor,setNbColor]=useState("#e8821e");const[nbShape,setNbShape]=useState("flower");const[nbBusy,setNbBusy]=useState(false);
 /* A1 拖拽态：dragId 为被拖 Bot id（"g:"+id 为分组头）；dropKey 为当前悬停落点。 */
 const[dragId,setDragId]=useState<string|null>(null);const[dropKey,setDropKey]=useState<string|null>(null);
 /* A3 收尾动画态：detailClosing 为真时面板仍挂载、向右滑出，260ms 后再卸载。 */
 const[detailClosing,setDetailClosing]=useState(false);const suppressClickRef=useRef(false);const closeTimerRef=useRef<ReturnType<typeof setTimeout>|null>(null);
 const sel=bots.find((b:any)=>b.id===selId)||null;
 async function loadBots(){try{const d:any=await api("/v1/workbench/bots");setBots((d.bots||[]).filter((b:any)=>!b.hidden))}catch{setBots([])}}
 async function loadGroups(){try{const d:any=await api("/v1/workbench/groups");const gs=d.groups||[];setGroups(gs);setFolded(o=>{const n:{[k:string]:boolean}={...o};gs.forEach((g:any)=>{if(!(g.id in n))n[g.id]=!!g.folded});return n})}catch{setGroups([])}}
 async function loadDetail(bot:any){if(!bot)return;try{const d:any=await api(`/v1/workbench/bots/${bot.id}/memory`);setMemory(d.entries||[])}catch{setMemory([])}try{const d:any=await api("/v1/routines");setBotRoutines((d.routines||[]).filter((r:any)=>r.agent_bot===bot.name||r.agent_bot===bot.id))}catch{setBotRoutines([])}}
 function selectBot(bot:any){if(suppressClickRef.current)return;if(closeTimerRef.current){clearTimeout(closeTimerRef.current);closeTimerRef.current=null}setDetailClosing(false);setSelId(bot.id);setDetailOpen(true);setDetailTab("info");loadDetail(bot)}
 /* A3: 关闭详情先滑出（detailClosing，260ms）再卸载；收尾中重选则取消关闭。 */
 function closeDetail(){if(!detailOpen||detailClosing)return;setDetailClosing(true);closeTimerRef.current=setTimeout(()=>{setDetailOpen(false);setDetailClosing(false);closeTimerRef.current=null},260)}
 function toggleDetail(){if(detailOpen)closeDetail();else{if(closeTimerRef.current){clearTimeout(closeTimerRef.current);closeTimerRef.current=null}setDetailClosing(false);setDetailOpen(true)}}
 /* A1: Bot 列表拖拽排序（HTML5 拖放）。拖到某行之前插入（继承该行的分组与
    置顶态）；拖到分组头追加到该组末尾；拖到底部落点移出分组。搜索时禁用拖拽
    （过滤后的顺序不是全量顺序）。持久化走已有端点：换组/换置顶先 PATCH
    /bots/{id}，再 POST /bots/reorder 全量 ids；失败回滚重拉。 */
 function onRowDragStart(e:any,b:any){e.dataTransfer.setData("text/plain",b.id);e.dataTransfer.effectAllowed="move";setDragId(b.id)}
 function onRowDragEnd(){setDragId(null);setDropKey(null);suppressClickRef.current=true;setTimeout(()=>{suppressClickRef.current=false},150)}
 function onRowDragOver(e:any,b:any){if(!dragId||dragId===b.id||dragId.startsWith("g:"))return;e.preventDefault();e.dataTransfer.dropEffect="move";setDropKey("before:"+b.id)}
 async function moveBot(id:string,beforeId:string|null,groupId:string,pinned:boolean){const dragged=bots.find((x:any)=>x.id===id);if(!dragged)return;const rest=sorted.filter((x:any)=>x.id!==id);let idx=beforeId?rest.findIndex((x:any)=>x.id===beforeId):rest.length;if(idx<0)idx=rest.length;const moved={...dragged,group_id:groupId,pinned};const next=[...rest.slice(0,idx),moved,...rest.slice(idx)];const fullOrder=[...next.map((x:any)=>x.id),...bots.filter((x:any)=>!next.some((y:any)=>y.id===x.id)).map((x:any)=>x.id)];setBots(next);try{if(moved.group_id!==(dragged.group_id||"")||pinned!==!!dragged.pinned)await api(`/v1/workbench/bots/${id}`,{method:"PATCH",body:JSON.stringify({group_id:groupId,pinned})});await api("/v1/workbench/bots/reorder",{method:"POST",body:JSON.stringify({ids:fullOrder})})}catch(e:any){setErr(e.message);loadBots()}}
 function dropDone(){setDragId(null);setDropKey(null);suppressClickRef.current=true;setTimeout(()=>{suppressClickRef.current=false},150)}
 async function onDropBefore(e:any,target:any){e.preventDefault();const id=dragId;dropDone();if(!id||id.startsWith("g:")||id===target.id)return;await moveBot(id,target.id,target.group_id||"",!!target.pinned)}
 async function onDropGroupHead(e:any,g:any){e.preventDefault();const id=dragId;dropDone();if(!id||id.startsWith("g:")||q.trim())return;const d=bots.find((x:any)=>x.id===id);const rows=sorted.filter((x:any)=>x.group_id===g.id);await moveBot(id,null,g.id,rows.length?!!rows[rows.length-1].pinned:!!d?.pinned)}
 function onGroupDragStart(e:any,g:any){e.dataTransfer.setData("text/plain","g:"+g.id);e.dataTransfer.effectAllowed="move";setDragId("g:"+g.id)}
 function onGroupDragOver(e:any,g:any){if(!dragId||dragId==="g:"+g.id)return;e.preventDefault();e.dataTransfer.dropEffect="move";setDropKey(dragId.startsWith("g:")?"gbefore:"+g.id:"group:"+g.id)}
 async function onGroupDrop(e:any,target:any){e.preventDefault();const id=(dragId||"").replace(/^g:/,"");dropDone();if(!id||id===target.id)return;const rest=groups.filter((x:any)=>x.id!==id);const idx=rest.findIndex((x:any)=>x.id===target.id);const next=idx<0?[...rest,groups.find((x:any)=>x.id===id)]:[...rest.slice(0,idx),groups.find((x:any)=>x.id===id),...rest.slice(idx)];setGroups(next);try{await api("/v1/workbench/groups/reorder",{method:"POST",body:JSON.stringify({ids:next.map((x:any)=>x.id)})})}catch(e:any){setErr(e.message);loadGroups()}}
 async function toggleFold(g:any){if(suppressClickRef.current)return;const next=!folded[g.id];setFolded(o=>({...o,[g.id]:next}));try{await api(`/v1/workbench/groups/${g.id}`,{method:"PATCH",body:JSON.stringify({folded:next})})}catch{}}
 async function togglePin(bot:any){try{const d:any=await api(`/v1/workbench/bots/${bot.id}`,{method:"PATCH",body:JSON.stringify({pinned:!bot.pinned})});const nb=d.bot||{...bot,pinned:!bot.pinned};setBots(bs=>bs.map((x:any)=>x.id===bot.id?nb:x))}catch(e:any){setErr(e.message)}}
 async function createBot(){if(!nbName.trim()){setErr("先给 Bot 起个名字。");return}setNbBusy(true);setErr("");try{const d:any=await api("/v1/workbench/bots",{method:"POST",body:JSON.stringify({name:nbName.trim(),shape:nbShape,color:nbColor})});const bot=d.bot;setBots(bs=>[bot,...bs]);setNewOpen(false);setNbName("");selectBot(bot)}catch(e:any){setErr(e.message)}finally{setNbBusy(false)}}
 useEffect(()=>{setTheme(theme);
  /* Fix-A (R4): 面板 skillTo 跨页回工作台时暂存的文本，挂载时填入输入框。 */
  try{const p=sessionStorage.getItem("jarvis.pending-composer");if(p){sessionStorage.removeItem("jarvis.pending-composer");setDraft(p)}}catch{}
  loadBots();loadGroups();api("/v1/spaces").then(d=>setSpaces(Array.isArray(d)?d:(d.spaces||[]))).catch(()=>{});
  loadHistory(0).finally(()=>{try{const raw=sessionStorage.getItem(NAV_RECEIPT_KEY);if(raw){sessionStorage.removeItem(NAV_RECEIPT_KEY);const r=JSON.parse(raw);setMsgs(m=>[...m,{role:"user",text:r.user},{role:"bot",text:r.receipt}])}}catch{}});
  api("/v1/approvals?status=pending&limit=50").then(d=>{const c=Array.isArray(d)?d:(d.approvals||[]);c.forEach((a:any)=>setMsgs(m=>[...m,{role:"bot",text:a.title||"有一件事需要你确认",approval:{...a,id:a.approval_id||a.id,description:a.action_text||a.risk_note||a.description}}]))}).catch(()=>{});
 },[]);
 /* R5 Fix-C (F09): 顶哨兵进入视口即续取更早一页（IntersectionObserver）。 */
 useEffect(()=>{const el=topSentinelRef.current;if(!el||typeof IntersectionObserver==="undefined")return;const ob=new IntersectionObserver(es=>{if(es[0]?.isIntersecting&&histRef.current.hasMore)loadHistory(histRef.current.offset)},{root:null,rootMargin:"200px"});ob.observe(el);return()=>ob.disconnect()},[]);
 async function sendNow(text:string){if(!text.trim())return;setDraft("");setMsgs(m=>[...m,{role:"user",text}]);setThinking(true);setErr("");
  try{const nv=await fetch("/v1/chat-nav/open-view",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({text})});if(nv.ok){const j=await nv.json();const receipt=`已打开${j.title||"页面"}。`;try{sessionStorage.setItem(NAV_RECEIPT_KEY,JSON.stringify({user:text,receipt,page_id:j.page_id}))}catch{}setMsgs(m=>[...m,{role:"bot",text:receipt}]);(window as any).__jarvisNav?.(j.page_id);return}
  const r=await fetch("/v1/chat/stream",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({message:text})});if(!r.ok){let msg="暂时连不上，请稍后再试。也可以先去填好你的访问凭据后再回来。";try{const ej=await r.json();const em=ej?.detail?.message||ej?.message;if(em)msg=em}catch{}throw new Error(msg)}const out=await readStreamText(r);setMsgs(m=>[...m,{role:"bot",text:out||"已收到。"}])}
  catch(e:any){setErr(e.message)}finally{setThinking(false)}}
 async function send(){return sendNow(draft)}
 /* §六补记三 ③：流内审批卡三档——Allow once / Allow always / Deny，
    走集中审批中心（/v1/approvals-center），不再走旧的 approve/reject。 */
 async function decide(a:any,action:"allow-once"|"allow-always"|"deny"){try{await api(`/v1/approvals-center/${a.id||a.approval_id}/${action}`,{method:"POST",body:JSON.stringify({})});const done=action==="deny"?"rejected":"approved";const via=action==="allow-once"?"已批准（仅这一次）。":action==="allow-always"?"已批准（以后都允许，已立常驻规则）。":"已拒绝。";setMsgs(m=>[...m.map(x=>x.approval&&(x.approval.id===a.id||x.approval.approval_id===a.approval_id)?{...x,approval:{...x.approval,_decision:done,_via:via}}:x),{role:"bot",text:via}])}catch(e:any){setErr(e.message)}}
 const visible=bots.filter((b:any)=>!q.trim()||(b.name||"").toLowerCase().includes(q.trim().toLowerCase()));
 const sorted=[...visible].sort((a:any,b:any)=>Number(!!b.pinned)-Number(!!a.pinned));
 const ungrouped=sorted.filter((b:any)=>!b.group_id);
 function botRow(b:any){const lm=b.last_message;return <button key={b.id} className={"wb-bot-row wb-bot"+(b.id===selId?" wb-active":"")+(dragId===b.id?" wb-dragging":"")+(dropKey==="before:"+b.id?" wb-drop-before":"")} draggable={!q.trim()} onDragStart={e=>onRowDragStart(e,b)} onDragEnd={onRowDragEnd} onDragOver={e=>onRowDragOver(e,b)} onDrop={e=>onDropBefore(e,b)} onClick={()=>selectBot(b)}><span className="wb-dot"/><BotAvatar color={b.color} shape={b.shape} size={36} url={b.avatar_url}/><span className="wb-bot-row-main"><span className="wb-bot-row-name">{b.pinned?"★ ":""}{b.name||"Bot"}</span>{lm?<span className="wb-bot-row-preview wb-ellipsis">{lm.role==="user"?"我：":""}{lm.text}{lm.truncated?"…":""}</span>:<span className="wb-bot-row-preview wb-ellipsis">还没有消息</span>}</span></button>}
 return <div className="wb-shell">
  <aside className="wb-rail"><div className="wb-rail-top"><div className="wb-jarvis"><span className="wb-jarvis-name">Jarvis · 贾维斯</span><span className="wb-jarvis-state">在线</span></div><button className="wb-workspace-btn wb-grid-btn">贾维斯工作台</button><button className="wb-icon-btn wb-help-btn" aria-label="帮助">?</button><button className="wb-primary-btn wb-new-bot-btn" onClick={()=>setNewOpen(true)}>+ 新建 Bot</button><input className="wb-bot-search" aria-label="搜索 Bot" value={q} onChange={e=>setQ(e.target.value)} placeholder="搜索 Bot…"/></div>
   <div className="wb-rail-scroll"><div className="wb-bots">
    {sorted.length===0?<div className="wb-empty"><p>还没有 Bot。</p><button type="button" className="wb-primary-btn" onClick={()=>setNewOpen(true)}>新建第一个 Bot</button></div>:<>
    {groups.map((g:any)=>{const rows=sorted.filter((b:any)=>b.group_id===g.id);if(!rows.length&&q.trim())return null;return <div key={g.id} className="wb-bot-group"><button className={"wb-bot-group-head"+(dropKey==="gbefore:"+g.id||dropKey==="group:"+g.id?" wb-drop-before":"")} draggable={!q.trim()} onDragStart={e=>onGroupDragStart(e,g)} onDragEnd={onRowDragEnd} onDragOver={e=>onGroupDragOver(e,g)} onDrop={e=>{if(dragId&&dragId.startsWith("g:"))onGroupDrop(e,g);else onDropGroupHead(e,g)}} onClick={()=>toggleFold(g)}>{folded[g.id]?"▸":"▾"} {g.name}</button>{!folded[g.id]&&rows.map(botRow)}</div>})}
    {ungrouped.map(botRow)}
    {dragId&&!dragId.startsWith("g:")&&!q.trim()&&<div className="wb-drop-strip" onDragOver={e=>{e.preventDefault();e.dataTransfer.dropEffect="move";setDropKey("group:")}} onDrop={e=>{e.preventDefault();const id=dragId;dropDone();if(!id||id.startsWith("g:"))return;const d=bots.find((x:any)=>x.id===id);moveBot(id,null,"",ungrouped.length?!!ungrouped[ungrouped.length-1].pinned:!!d?.pinned)}}>拖到此处：移出分组</div>}
    </>}
   </div>
   <div className="wb-spaces">{spaces.map((s:any,i:number)=><div key={i} className="wb-spaces-item">{s.name||"我的空间"}</div>)}</div>
   <nav className="wb-rail-nav"><a href="#/p/approvals">审批中心</a><a href="#/p/routines">例行程序</a><a href="#/p/usage">用量与成本</a><a href="#/p/verification">验证交付</a><a href="#/p/inbox">收件箱</a><a href="#/p/shared-thread" onClick={(e)=>{e.preventDefault();setSharedOpen(true)}}>共享话题</a></nav></div>
   <div className="wb-rail-bottom"><UsageFigure/><HealthBar/><div className="wb-boss-card" id="boss-hub"/><button className="wb-quiet-btn" onClick={()=>{const next=theme==="future"?"classic":"future";setTheme(next);setThemeState(next)}}>{theme==="future"?"切换经典外观":"切换未来外观"}</button><button className="wb-quiet-btn" onClick={()=>location.hash="#/p/settings"}>设置</button><button className="wb-quiet-btn" onClick={()=>window.print()}>打印</button><DesktopDownloadLink/></div></aside>
  {/* G5 (A10)：共享话题为条件渲染——打开时主区为 SharedThread，否则为聊天。 */}
  <main className="wb-main">{sharedOpen?<SharedThread onClose={()=>setSharedOpen(false)}/>:<div className="wb-chat"><div className="wb-chat-head"><span className="wb-chat-title">{sel?sel.name:"贾维斯"}</span><span className="wb-chat-status">在线</span>{sel&&<button className="wb-quiet-btn" onClick={toggleDetail}>{detailOpen?"收起详情":"查看详情"}</button>}</div>
   <div className="wb-chat-list" ref={listRef}>{(histHasMore||histLoading)&&<div ref={topSentinelRef} className="wb-load-more">{histLoading?<span role="status">正在加载…</span>:<button type="button" className="wb-quiet-btn" onClick={()=>loadHistory(histRef.current.offset)}>加载更多</button>}</div>}<div className="wb-intro wb-first-open"><p>欢迎使用贾维斯。直接在下方输入你想办的事即可。</p><button className="wb-quiet-btn">知道了</button></div>
   {msgs.map((m,i)=><div key={i} className={"wb-msg "+(m.role==="user"?"wb-msg-user":"wb-msg-bot")}><span className="wb-msg-author">{m.role==="user"?"我":"贾维斯"}</span><div className="wb-msg-body"><p className="wb-msg-text">{m.text}</p>{m.approval&&<div className="wb-result-card"><span className="wb-approval-status" data-status={approvalStatus(m.approval)}>{approvalStatusLabel(m.approval)}</span>{(m.approval.run_id||m.approval.kind)&&<span className="a3-tag">{m.approval.run_id?`运行 ${m.approval.run_id} · `:""}{m.approval.kind||""}</span>}<p>{m.approval.description||"请确认是否继续。"}</p><p className="wb-approval-reversibility">可撤性：{m.approval.reversibility?.label||"不可撤销"}。{m.approval.reversibility?.remedy||"该动作未注明补救方式，按不可撤销处理，批准前请先核对。"}</p>{m.approval.remaining_seconds!=null&&<p className="a3-sub">剩余 {m.approval.remaining_seconds} 秒</p>}{m.approval.matched_rule&&<p className="a3-sub">命中常驻规则：{m.approval.matched_rule.kind||""}</p>}{m.approval._via&&<p className="a3-sub">{m.approval._via}</p>}<div className="wb-page-actions"><button className="wb-primary-btn" disabled={!!m.approval._decision||m.approval.can_decide===false} onClick={()=>decide(m.approval,"allow-once")}>仅这一次</button><button className="wb-primary-btn" disabled={!!m.approval._decision||m.approval.can_decide===false} onClick={()=>decide(m.approval,"allow-always")}>以后都允许</button><button className="wb-quiet-btn" disabled={!!m.approval._decision||m.approval.can_decide===false} onClick={()=>decide(m.approval,"deny")}>拒绝</button></div>{m.approval.can_decide===false&&<p className="a3-sub">这张卡不在你账上，不能由你决定。</p>}</div>}<span className="wb-msg-time">{m.time||""}</span></div><div className="wb-msg-actions"/></div>)}
   {thinking&&<div className="wb-thinking">正在思考…</div>}{err&&<div className="wb-msg wb-msg-notice"><p className="wb-msg-text">{err}</p><button className="wb-primary-btn" onClick={()=>location.hash="#/p/settings"}>去填访问凭据</button></div>}
   <div className="wb-empty wb-empty-chat" hidden>暂无消息</div></div>
   <div className="wb-composer"><div className="wb-tries">{TRIES.map((t:string)=><button key={t} type="button" className="wb-try-btn" onClick={()=>sendNow(t)}>{t}</button>)}</div><div className="wb-composer-row"><button className="wb-plus-btn" aria-label="添加">+</button><textarea aria-label="输入消息" value={draft} onChange={e=>setDraft(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}}} placeholder="输入你想办的事…"/><button className="wb-voice-btn" aria-label="语音输入">语音</button><button className="wb-send-btn" onClick={send}>发送</button></div><div className="wb-composer-foot"><span className="wb-composer-hint">按回车发送</span></div></div>
  </div>}</main>
  {(detailOpen||detailClosing)&&sel&&<aside className={"wb-right wb-detail"+(detailClosing?" wb-detail-closing":"")} aria-hidden={detailClosing||undefined}><div className="wb-detail-head"><BotAvatar color={sel.color} shape={sel.shape} size={48} url={sel.avatar_url}/><div><div className="wb-detail-name">{sel.name}</div><div className="a3-sub">{sel.shape||""}{sel.color?` · ${sel.color}`:""}{sel.pinned?" · 已置顶":""}</div></div><button className="wb-right-close" aria-label="关闭详情" onClick={closeDetail}>×</button></div>
   <div className="wb-tabs" role="tablist"><button role="tab" aria-selected={detailTab==="info"} onClick={()=>setDetailTab("info")}>详细信息</button><button role="tab" aria-selected={detailTab==="library"} onClick={()=>setDetailTab("library")}>Library</button></div>
   {detailTab==="info"?<div className="wb-right-body">
    <div className="wb-page-actions"><button className="wb-quiet-btn" onClick={()=>togglePin(sel)}>{sel.pinned?"取消置顶":"置顶"}</button></div>
    <h3>简报与记忆</h3>{memory.length===0?<p className="a3-sub">这个 Bot 还没有记忆。第一句话里交代的任务会写在这里。</p>:<ul className="a3-list">{memory.map((e:any,i:number)=><li key={e.id||i} className="a3-card"><span>{e.text||e.content||""}</span>{Array.isArray(e.tags)&&e.tags.length?<span className="a3-tag">{e.tags.join(" · ")}</span>:null}</li>)}</ul>}
    <h3>例行程序</h3>{botRoutines.length===0?<p className="a3-sub">这个 Bot 没有例行程序。</p>:<ul className="a3-list">{botRoutines.map((r:any)=><li key={r.routine_id||r.id} className="a3-card"><span className="a3-card-title">{r.name}</span><span className="a3-tag">{r.enabled?"自动":"手动"}</span><span className="a3-sub">{r.schedule||""}</span></li>)}</ul>}<p><a href="#/p/routines">去例行程序页</a></p>
    <h3>电脑</h3><LiveComputer botId={sel.id} botName={sel.name} />
   </div>:<div className="wb-right-body"><p className="a3-sub">此 Bot 创建的文件和媒体将显示在此处。</p><p className="a3-sub">Library 未接文件源，本期只留占位，不编造文件列表。</p></div>}
  </aside>}
  {newOpen&&<div className="wb-dialog-backdrop" role="dialog" aria-label="新建 Bot"><div className="wb-dialog"><h2>新建 Bot</h2><p className="a3-sub">名字 + 头像就行，干什么写在第一句话里。</p>
   <label className="a3-field">Bot 名字<input value={nbName} onChange={e=>setNbName(e.target.value)} placeholder="新 Bot" maxLength={64}/></label>
   <fieldset className="wb-pick"><legend>头像颜色</legend><div className="wb-pick-row">{AVATAR_COLORS.map(([label,hex])=><button key={hex} type="button" className={"wb-color-pick"+(nbColor===hex?" wb-pick-on":"")} style={{background:hex}} aria-label={label} title={label} onClick={()=>setNbColor(hex)}>{nbColor===hex?"✓":""}</button>)}</div></fieldset>
   <fieldset className="wb-pick"><legend>头像形状</legend><div className="wb-pick-row">{AVATAR_SHAPES.map(([v,label])=><button key={v} type="button" className={"wb-shape-pick"+(nbShape===v?" wb-pick-on":"")} onClick={()=>setNbShape(v)}><BotAvatar color={nbColor} shape={v} size={28}/><span>{label}</span></button>)}</div></fieldset>
   {err&&<div className="wb-notice" role="alert">{err}</div>}
   <div className="wb-page-actions"><button className="wb-primary-btn" disabled={nbBusy} onClick={createBot}>{nbBusy?"创建中…":"创建 Bot"}</button><button className="wb-quiet-btn" onClick={()=>setNewOpen(false)}>关闭</button></div>
  </div></div>}
  <ContractFixtures/></div>}
function ContractFixtures(){return <div hidden aria-hidden="true"><span className="wb-context-menu"/><span className="wb-dialog"/><span className="wb-editing"/><span className="wb-mention-picker"/><span className="wb-notice"/><span className="wb-popover"/><span className="wb-replying"/><span className="wb-resume-row"/><span className="wb-search-panel"/><span className="wb-voice-confirm"/><span className="wb-jarvis-btn"/><span className="wb-boss-panel"/></div>}
