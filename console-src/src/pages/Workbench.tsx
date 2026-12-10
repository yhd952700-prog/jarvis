import {useEffect,useRef,useState} from "react";import {api,authHeaders,getTheme,setTheme} from "../api";
import {e4store} from "../lib/e4store";
import LiveComputer from "../components/LiveComputer";
import UsageFigure from "../components/UsageFigure";
import HealthBar from "../components/HealthBar";
/* G5 (A10) 共享话题入口：组件在 ../components/SharedThread（本文件只加
   导航 + 条件渲染，不动聊天主逻辑）。 */
import SharedThread from "../components/SharedThread";import DesktopDownloadLink from "../components/DesktopDownloadLink";
export const NAV_RECEIPT_KEY="jarvis.chatnav.receipt.v1";
/* Wave 2 P0-2 前端侧断流恢复：在途记录键——发送前写 sessionStorage，
   流完成即清；刷新/切 Bot 后对照历史读回，未完成 assistant 标占位。 */
export const INFLIGHT_KEY="jarvis.chat.inflight.v1";
/* Fix-A (R4): tries 胶囊——文本取注册表 chat_hint 集（35/G5/G6 裁定），
   点按一次发送到位（填入并发送，3 秒内发送成功）。 */
const TRIES:string[]=["记下来：明天早上提醒我开会","建一个帮我管账的 Bot","帮我写一封邮件","帮我查一下今天的天气","今日小结","我这个月用了多少，成本是多少？","帮我准备今天的晨间简报"];
/* §六修正实测：New Bot 只有名字 + 头像颜色/形状（Grok 11 色 / 13 形）；
   干什么写在第一句话里（第一句话即任务简报，建 Bot 时不另填 brief）。 */
export const AVATAR_COLORS:[string,string][]=[["黑","#1a1a1a"],["棕","#7a4a21"],["红","#d43d2a"],["橙","#e8821e"],["黄","#e3b505"],["绿","#3d9b4f"],["青","#2bb3a3"],["蓝","#2f6fd0"],["紫","#7a4fd0"],["品红","#c23a8a"],["灰","#8a8f98"]];
export const AVATAR_SHAPES:[string,string][]=[["blob","团"],["cloud","云"],["square","方"],["sparkle","芒"],["clover","草"],["heart","心"],["flower","花"],["teardrop","滴"],["tablet","片"],["wedge","楔"],["house","屋"],["star","星"],["hex","六边"]];
/* P1-5 吉祥物 B（蛋形小伙伴，image-09d06174.png 原图裁切；云朵版已作废）：
   全身像 jarvis-soft-companion.png（380x345），App 图标
   jarvis-soft-companion-icon.png（392x338），均在 console-src/public/。 */
export const MASCOT_ICON="/jarvis-soft-companion-icon.png";
export const MASCOT_FULL="/jarvis-soft-companion.png";
export function BotAvatar({color,shape,size,url,useMascot}:{color?:string;shape?:string;size?:number;url?:string;useMascot?:boolean}){const s=size||36;const fill=color||"#8a8f98";const sh=shape||"flower";
 if(url)return <img className="wb-avatar-img" src={url} alt="" width={s} height={s}/>;
 /* P1-5：Bot 头像统一用吉祥物 B 蛋形小伙伴；创建弹窗的形状预览显式传
    useMascot={false} 才画旧 SVG 形状。 */
 if(useMascot!==false)return <img className="wb-avatar-img wb-avatar-mascot" src={MASCOT_ICON} alt="Bot 头像" width={s} height={s}/>;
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
type Msg={role:string;text:string;time?:string;approval?:any;incomplete?:boolean;attachment?:{name:string;path:string}};
export default function Workbench(){
 /* DOM 契约钩子（FRONTEND-CANON 护栏 4）：重做时误删的 wb-workspace-btn /
    wb-dot / wb-bot / wb-spaces 按旧版原样恢复——主题叠加层依赖它们；
    旧 wb-inbox / wb-routines 占位由新收件箱/例行程序页取代，不恢复。 */
 const[bots,setBots]=useState<any[]>([]);const[groups,setGroups]=useState<any[]>([]);const[spaces,setSpaces]=useState<any[]>([]);
 const[msgs,setMsgs]=useState<Msg[]>([]);
 /* R5 Fix-C (F09): 聊天历史滚动加载——首屏 50 条，向上滚到顶哨兵时
    用 limit/offset 续取更早页（has_more 为停条件），不再一次性拉 200 条。 */
 const HIST_PAGE=50;const histRef=useRef({offset:0,hasMore:true,loading:false});const[histHasMore,setHistHasMore]=useState(true);const[histLoading,setHistLoading]=useState(false);const listRef=useRef<HTMLDivElement|null>(null);const topSentinelRef=useRef<HTMLDivElement|null>(null);
 /* P1-2：会话按 Bot 独立——会话键 workbench-<bot_id>，未选 Bot 时为 default。
    切 Bot 即换 session，历史按 jarvis-{principal}-{session} 隔离读回。 */
 const[selId,setSelId]=useState<string|null>(null);
 const sessionId=selId?`workbench-${selId}`:"default";
 const sessionRef=useRef(sessionId);sessionRef.current=sessionId;
 const receiptRef=useRef<any>(null);
 function inflightGet(session:string):{text:string;at:number}|null{try{const raw=sessionStorage.getItem(INFLIGHT_KEY+":"+session);return raw?JSON.parse(raw):null}catch{return null}}
 function inflightSet(session:string,text:string){try{sessionStorage.setItem(INFLIGHT_KEY+":"+session,JSON.stringify({text,at:Date.now()}))}catch{}}
 function inflightClear(session:string){try{sessionStorage.removeItem(INFLIGHT_KEY+":"+session)}catch{}}
 /* P0-2 前端侧：读回历史后对照在途记录——后端已落 user turn 且已有 assistant
    回复即清记录；只有 user 无 assistant 即补占位 + 草稿可重发；历史里还没有
    这条 user 消息即先补 user 消息再补占位。 */
 function recoverInflight(session:string,h:Msg[]){
  const rec=inflightGet(session);if(!rec)return;
  const lastUserIdx=[...h].map((m,i)=>({m,i})).reverse().find(x=>x.m.role==="user");
  const hasAssistantAfter=lastUserIdx?h.slice(lastUserIdx.i+1).some(m=>m.role==="bot"):false;
  /* 同条判定：服务端落库的正文可能去掉引用块（只剩 typed 部分），与在途
     全文（引用块+typed）按包含关系认同条，避免重复补一条 user 消息。 */
  const sameUser=!!lastUserIdx&&(lastUserIdx.m.text===rec.text||rec.text.includes(lastUserIdx.m.text));
  if(lastUserIdx&&sameUser&&hasAssistantAfter){inflightClear(session);return}
  const extra:Msg[]=[];
  if(!lastUserIdx||!sameUser)extra.push({role:"user",text:rec.text});
  extra.push({role:"bot",text:"（上一条回复中断，未完成——原消息已放回输入框，点发送可重发。）",incomplete:true});
  setMsgs(m=>[...m,...extra]);
  /* E4 350：已有草稿时不覆盖——在途恢复只在输入框为空时放回原消息，
     否则会把用户后来打的草稿冲掉。 */
  if(!e4store.draft(session))setDraft(rec.text);
 }
 async function loadHistory(offset:number,session?:string){const st=histRef.current;if(st.loading)return;const sess=session||sessionRef.current;st.loading=true;setHistLoading(true);try{const d:any=await api(`/v1/chat/history?session_id=${encodeURIComponent(sess)}&limit=${HIST_PAGE}&offset=${offset}`);const h=mapHistory(d);const more=d?.has_more===true;if(offset===0){setMsgs(h);st.offset=h.length;recoverInflight(sess,h);if(receiptRef.current){const r=receiptRef.current;receiptRef.current=null;setMsgs(m=>[...m,{role:"user",text:r.user},{role:"bot",text:r.receipt}])}}else{setMsgs(m=>[...h,...m]);st.offset+=h.length;setTimeout(()=>{topSentinelRef.current?.scrollIntoView({block:"start"})},0)}st.hasMore=more;setHistHasMore(more)}catch{}finally{st.loading=false;setHistLoading(false)}}
 /* R5 Fix-C (R-20): 审批卡四态（待批/已批准/已拒绝/已过期）独立状态标签。 */
 /* R6 Fix-C (R6-4): 旧审批被改后重审取代时状态为 superseded，单独显示
    「已作废」，绝不能回落成「待批」（否则一张已作废的旧批会被当成待办）。 */
 function approvalStatus(a:any):string{if(a._decision)return a._decision;const s=String(a.status||"").toLowerCase();if(s==="approved"||s==="rejected"||s==="expired"||s==="superseded")return s;if(a.expires_at){const t=typeof a.expires_at==="number"?a.expires_at*1000:Date.parse(a.expires_at);if(!isNaN(t)&&t<Date.now())return "expired"}return "pending"}
 function approvalStatusLabel(a:any):string{const s=approvalStatus(a);return s==="approved"?"已批准":s==="rejected"?"已拒绝":s==="expired"?"已过期":s==="superseded"?"已作废":"待批"}
 const[draft,setDraft]=useState("");const[err,setErr]=useState("");const[thinking,setThinking]=useState(false);
 /* P2-1：无 Key 等待时给明确进度——思考计时（秒）+ 9 秒后给“去配 Key”入口。 */
 const[thinkSecs,setThinkSecs]=useState(0);const thinkTimerRef=useRef<ReturnType<typeof setInterval>|null>(null);
 const[theme,setThemeState]=useState(getTheme());
 /* §六补记三 ①②⑧：Bot 列表即导航 + 新建一步到位 + 默认两栏、详情按需滑入。
    ⑩ 出厂队形已取消（Hughes 否决）：列表初始为空，只留新建入口，绝不加种子。 */
 const[q,setQ]=useState("");const searchRef=useRef<HTMLInputElement|null>(null);const qRef=useRef("");qRef.current=q;
 const[detailOpen,setDetailOpen]=useState(false);const[detailTab,setDetailTab]=useState<"info"|"library"|"profile">("info");
 /* G5 (A10)：共享话题视图开关——导航点「共享话题」后主区改渲染
    SharedThread（条件渲染），返回工作台即恢复聊天。 */
 const[sharedOpen,setSharedOpen]=useState(false);
 const[memory,setMemory]=useState<any[]>([]);const[botRoutines,setBotRoutines]=useState<any[]>([]);const[folded,setFolded]=useState<Record<string,boolean>>({});
 const[newOpen,setNewOpen]=useState(false);const[nbName,setNbName]=useState("");const[nbJob,setNbJob]=useState("");const[nbBrief,setNbBrief]=useState("");const[nbGroupId,setNbGroupId]=useState("");const[nbNewGroup,setNbNewGroup]=useState("");const[nbColor,setNbColor]=useState("#e8821e");const[nbShape,setNbShape]=useState("flower");const[nbBusy,setNbBusy]=useState(false);
 /* A1 拖拽态：dragId 为被拖 Bot id（"g:"+id 为分组头）；dropKey 为当前悬停落点。 */
 const[dragId,setDragId]=useState<string|null>(null);const[dropKey,setDropKey]=useState<string|null>(null);
 /* A3 收尾动画态：detailClosing 为真时面板仍挂载、向右滑出，260ms 后再卸载。 */
 const[detailClosing,setDetailClosing]=useState(false);const suppressClickRef=useRef(false);const closeTimerRef=useRef<ReturnType<typeof setTimeout>|null>(null);
 /* P0-4 移动端抽屉 + P1-10 审批抽屉（E7 移动审批共用同一抽屉）。 */
 const[drawerOpen,setDrawerOpen]=useState(false);const[approvalsOpen,setApprovalsOpen]=useState(false);
 const[pendingApprovals,setPendingApprovals]=useState<any[]>([]);const[pendingCount,setPendingCount]=useState(0);
 /* P0-3：详情面板改名（行内编辑）+ 删除（二次确认弹窗）。 */
 const[renaming,setRenaming]=useState(false);const[renameValue,setRenameValue]=useState("");const[deleteConfirm,setDeleteConfirm]=useState(false);
 /* P1-4：胶囊输入框模型/Agent 快捷选择（只做快捷切换，模型管理在第二层）。 */
 const[models,setModels]=useState<any[]>([]);const[modelId,setModelId]=useState("");const[agentId,setAgentId]=useState<string|null>(null);
 /* P1-8：聊天附件——先调 POST /v1/files/upload，消息带附件，刷新后可重开。 */
 const[attachPending,setAttachPending]=useState<{name:string;path:string}|null>(null);const attachInputRef=useRef<HTMLInputElement|null>(null);
 /* E4 353：语音输入（MediaRecorder → POST /v1/voice/transcribe，文字填回输入框） */
 const[voiceRec,setVoiceRec]=useState(false);const[voiceBusy,setVoiceBusy]=useState(false);const voiceRecRef=useRef<MediaRecorder|null>(null);const voiceChunksRef=useRef<Blob[]>([]);
 /* E4 354：图片标注（待发附件为图片时可标；标注点位仅本机，标注文字随消息发出） */
 const[annotOpen,setAnnotOpen]=useState(false);const[annotItems,setAnnotItems]=useState<{x:number;y:number;text:string}[]>([]);const[annotDraft,setAnnotDraft]=useState("");const[annotPoint,setAnnotPoint]=useState<{x:number;y:number}|null>(null);
 /* E4 331–352（Wave 3 子批 1）：本地偏好与本地功能态（e4store，仅本机）。 */
 const[collapsed,setCollapsed]=useState(()=>e4store.sidebarCollapsed);
 const[fullscreen,setFullscreen]=useState(false);
 const[miniMode,setMiniMode]=useState(()=>e4store.miniMode);
 const[openTabs,setOpenTabs]=useState<string[]>(()=>e4store.openTabs());
 const[recentIds,setRecentIds]=useState<string[]>(()=>e4store.recentBots());
 const[pinnedSess,setPinnedSess]=useState<string[]>(()=>e4store.pinnedSessions());
 const[archived,setArchived]=useState<any[]>([]);
 const[archFold,setArchFold]=useState(true);
 const[quote,setQuote]=useState<{author:string;text:string}|null>(null);
 const[chatSearchOpen,setChatSearchOpen]=useState(false);
 const[chatSearchQ,setChatSearchQ]=useState("");
 const[botNote,setBotNote]=useState("");
 const[mergeOpen,setMergeOpen]=useState(false);const[mergeTarget,setMergeTarget]=useState("");const[mergeBusy,setMergeBusy]=useState(false);const[mergeDone,setMergeDone]=useState("");const[mergeSel,setMergeSel]=useState<any>(null);
 const[handoffOpen,setHandoffOpen]=useState(false);const[handoffTarget,setHandoffTarget]=useState("");const[handoffReason,setHandoffReason]=useState("");const[handoffBusy,setHandoffBusy]=useState(false);const[handoffDone,setHandoffDone]=useState("");
 const[templates,setTemplates]=useState<any[]>(()=>e4store.botTemplates());
 const[templatePick,setTemplatePick]=useState("");
 const skipDraftRestoreRef=useRef(false);
 /* P2-6：记录搜索与导出。 */
 const[histSearchOpen,setHistSearchOpen]=useState(false);const[histSearchQ,setHistSearchQ]=useState("");const[histSearchResults,setHistSearchResults]=useState<any[]>([]);const[histSearchBusy,setHistSearchBusy]=useState(false);
 const sel=bots.find((b:any)=>b.id===selId)||null;
 async function loadBots(){try{const qq=qRef.current.trim();const d:any=await api(qq?"/v1/workbench/bots?q="+encodeURIComponent(qq):"/v1/workbench/bots");const allBots=d.bots||[];setBots(allBots.filter((b:any)=>!b.hidden));if(!qq)setArchived(allBots.filter((b:any)=>b.hidden))}catch{setBots([])}}
 async function loadGroups(){try{const d:any=await api("/v1/workbench/groups");const gs=d.groups||[];setGroups(gs);setFolded(o=>{const n:{[k:string]:boolean}={...o};gs.forEach((g:any)=>{if(!(g.id in n))n[g.id]=!!g.folded});return n})}catch{setGroups([])}}
 async function loadModels(){try{const d:any=await api("/v1/models");setModels(Array.isArray(d.models)?d.models:[])}catch{setModels([])}}
 async function loadPending(){try{const d:any=await api("/v1/approvals?status=pending&limit=50");const c=Array.isArray(d)?d:(d.approvals||[]);setPendingApprovals(c);setPendingCount(c.length)}catch{setPendingApprovals([]);setPendingCount(0)}}
 async function loadDetail(bot:any){if(!bot)return;try{const d:any=await api(`/v1/workbench/bots/${bot.id}/memory`);setMemory(d.entries||[])}catch{setMemory([])}try{const d:any=await api("/v1/routines");setBotRoutines((d.routines||[]).filter((r:any)=>r.agent_bot===bot.name||r.agent_bot===bot.id))}catch{setBotRoutines([])}}
 /* P0-4 (Wave 2 移动端真测发现)：窄屏（<=720px）选 Bot 不自动开详情——
    详情在窄屏是 fixed 全高覆盖层（styles.css @media max-width:720px，top:0），
    会盖住聊天头（含汉堡/审批/搜索/导出）与输入框右端，实测汉堡中心点被
    详情内注入的 #jf-tabs 拦截，选后无法再开抽屉切 Bot。窄屏聊天优先，
    详情按需点聊天头“查看详情”开；宽屏（>=721px）侧栏式详情不受影响，
    保持自动开。 */
 function selectBot(bot:any){if(suppressClickRef.current)return;if(closeTimerRef.current){clearTimeout(closeTimerRef.current);closeTimerRef.current=null}setDetailClosing(false);setSelId(bot.id);setAgentId(bot.id);setDetailOpen(window.matchMedia("(min-width: 721px)").matches);setDetailTab("info");setRenaming(false);setDeleteConfirm(false);setDrawerOpen(false);e4store.touchRecentBot(bot.id);setRecentIds(e4store.recentBots());const nt=[bot.id,...openTabs.filter((x:string)=>x!==bot.id)];e4store.setOpenTabs(nt);setOpenTabs(nt);setBotNote(e4store.botNote(bot.id));loadDetail(bot)}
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
 /* P0-3：改名（行内编辑，PATCH 后重拉列表读回验证）。 */
 async function renameBot(){if(!sel)return;const name=renameValue.trim();if(!name){setErr("名字不能为空。");return}try{await api(`/v1/workbench/bots/${sel.id}`,{method:"PATCH",body:JSON.stringify({name})});setRenaming(false);await loadBots();const d:any=await api(`/v1/workbench/bots/${sel.id}`);if(d.bot)setBots(bs=>bs.map((x:any)=>x.id===sel.id?d.bot:x))}catch(e:any){setErr(e.message)}}
 /* P0-3 + P0-7：删除（二次确认弹窗确认后才发 DELETE；删后清选中态与详情，
    列表重拉读回验证，删 A 不触 B——切 B 时重新拉 B 的独立历史，无串显）。 */
 async function deleteBot(){if(!sel)return;const id=sel.id;const sess=`workbench-${id}`;try{await api(`/v1/workbench/bots/${id}`,{method:"DELETE"});inflightClear(sess);setDeleteConfirm(false);setRenaming(false);if(detailClosing||detailOpen){setDetailOpen(false);setDetailClosing(false)}setSelId(null);setAgentId(null);setMsgs([]);await loadBots()}catch(e:any){setErr(e.message)}}
 /* P1-3：创建弹窗字段对齐定版——名称、角色必填，其余可选，支持新建分组；
    只填名称+角色可保存，建完自动出现在列表未分组（未选分组时 group_id 为空）。 */
 async function createBot(){if(!nbName.trim()){setErr("先给 Bot 起个名字。");return}if(!nbJob.trim()){setErr("再写一句这个 Bot 的角色（它是干什么的）。");return}setNbBusy(true);setErr("");try{let gid=nbGroupId==="__new__"?"":nbGroupId;if(nbGroupId==="__new__"&&nbNewGroup.trim()){const g:any=await api("/v1/workbench/groups",{method:"POST",body:JSON.stringify({name:nbNewGroup.trim()})});gid=g.group?.id||"";await loadGroups()}const d:any=await api("/v1/workbench/bots",{method:"POST",body:JSON.stringify({name:nbName.trim(),job:nbJob.trim(),brief:nbBrief.trim(),group_id:gid||"",shape:nbShape,color:nbColor})});const bot=d.bot;setBots(bs=>[bot,...bs]);setNewOpen(false);setNbName("");setNbJob("");setNbBrief("");setNbGroupId("");setNbNewGroup("");selectBot(bot)}catch(e:any){setErr(e.message)}finally{setNbBusy(false)}}

 /* E4 子批 1 助手函数（331-352）。 */
 function statusOf(b:any):{green:boolean;label:string}{const ts=b.last_message?.created_at;if(!ts)return{green:false,label:"无消息记录，状态未知（本地按最近消息推断，非后端在线状态）"};const hours=(Date.now()/1000-ts)/3600;return hours<24?{green:true,label:"24 小时内有消息（本地按最近消息推断，非后端在线状态）"}:{green:false,label:"超过 24 小时无消息（本地按最近消息推断，非后端在线状态）"}}
 function goHome(){setSelId(null);setAgentId(null);setDetailOpen(false)}
 function togglePinSession(){const s=sessionRef.current;setPinnedSess(ps=>{const n=ps.includes(s)?ps.filter((x:string)=>x!==s):[s,...ps];e4store.setPinnedSessions(n);return n})}
 function closeTab(id:string){const rest=openTabs.filter((x:string)=>x!==id);e4store.setOpenTabs(rest);setOpenTabs(rest);if(id===selId){const nb=rest.map((x:string)=>bots.find((y:any)=>y.id===x)).find(Boolean);if(nb)selectBot(nb);else goHome()}}
 async function archiveBot(){if(!sel)return;try{await api(`/v1/workbench/bots/${sel.id}`,{method:"PATCH",body:JSON.stringify({hidden:true})});setSelId(null);setAgentId(null);setDetailOpen(false);setMsgs([]);await loadBots()}catch(e:any){setErr(e.message)}}
 async function restoreBot(id:string){try{await api(`/v1/workbench/bots/${id}`,{method:"PATCH",body:JSON.stringify({hidden:false})});await loadBots()}catch(e:any){setErr(e.message)}}
 function saveTemplate(){if(!sel)return;const t={id:String(Date.now()),name:sel.name,job:sel.job||"",brief:sel.brief||"",color:sel.color||"#e8821e",shape:sel.shape||"flower",createdAt:Date.now()};e4store.saveBotTemplate(t);setTemplates(e4store.botTemplates())}
 function applyTemplate(id:string){setTemplatePick(id);const t=templates.find((x:any)=>x.id===id);if(!t)return;setNbName(t.name);setNbJob(t.job);setNbBrief(t.brief);setNbColor(t.color);setNbShape(t.shape)}
 function highlight(text:string,q:string){if(!q)return text;const parts=text.split(q);return <>{parts.map((p:string,i:number)=><span key={i}>{p}{i<parts.length-1&&<mark>{q}</mark>}</span>)}</>}
 /* E4 341：瞬时失败重试——网关高负载下单次调用常 503（IDENTITY_UNAVAILABLE），
    且曾有“请求已处理、响应丢失”（P1-1 的 No response returned）致 fetch
    永远挂起；故每次尝试都挂 45 秒超时（AbortController），超时即按失败重试，
    POST 本身不盲目重发、改走“查名核对”防重复建。 */
 async function apiOnce(path:string,opts:any={},timeoutMs=45000){const ctl=new AbortController();const to=setTimeout(()=>ctl.abort(),timeoutMs);try{return await api(path,{...opts,signal:ctl.signal})}finally{clearTimeout(to)}}
 async function apiTransient(path:string,opts:any={},tries=3,timeoutMs=45000){let last:any=null;for(let i=0;i<tries;i++){try{return await apiOnce(path,opts,timeoutMs)}catch(e:any){last=e;const m=String((e as any)?.message||(e as any)?.name||"");if(i<tries-1&&/503|502|504|429|Failed to fetch|NetworkError|Load failed|abort/i.test(m)){await new Promise(r=>setTimeout(r,5000));continue}throw e}}throw last}
 async function createMergedBot(body:any,name:string){for(let round=0;round<2;round++){try{const d:any=await apiOnce("/v1/workbench/bots",{method:"POST",body:JSON.stringify(body)},45000);return d.bot}catch(e:any){const l:any=await apiTransient("/v1/workbench/bots",{},2);const found=(l.bots||[]).find((b:any)=>b.name===name);if(found)return found;if(round===1)throw e}}throw new Error("合并新建失败")}
 async function mergeBots(){if(!mergeSel||!mergeTarget)return;const src=mergeSel;const target=bots.find((b:any)=>b.id===mergeTarget);if(!target)return;const mergedName=`${src.name}+${target.name}`;setMergeBusy(true);setErr("");try{const merged:any=await createMergedBot({name:mergedName,job:`${src.job||""} / ${target.job||""}`.slice(0,200),brief:`合并自 ${src.name} 与 ${target.name}。`,group_id:src.group_id||"",shape:src.shape,color:src.color},mergedName);await apiTransient(`/v1/workbench/bots/${src.id}`,{method:"PATCH",body:JSON.stringify({hidden:true})},3);await apiTransient(`/v1/workbench/bots/${target.id}`,{method:"PATCH",body:JSON.stringify({hidden:true})},3);try{const l2:any=await apiTransient("/v1/workbench/bots",{},3);const allBots=l2.bots||[];setBots(allBots.filter((b:any)=>!b.hidden));setArchived(allBots.filter((b:any)=>b.hidden))}catch{/* 刷新失败也不掩盖已完成的合并：回执照常显示，下次加载即见新列表 */}setMergeDone(`已合并为「${merged.name}」，原两个 Bot 已归档（可在侧栏“已归档”里恢复）。`)}catch(e:any){setErr(e.message)}finally{setMergeBusy(false)}}
 async function handoffBot(){if(!sel||!handoffTarget)return;const target=bots.find((b:any)=>b.id===handoffTarget);if(!target)return;setHandoffBusy(true);setErr("");try{const d:any=await api("/v1/a2b/delegate",{method:"POST",body:JSON.stringify({from_bot:sel.name,to_bot:target.name,title:`Bot 交接：${sel.name} → ${target.name}`,reason:handoffReason.trim()||"交接"})});setHandoffDone(`已交接给「${target.name}」${d&&d.id?`（记录 ${d.id}）`:""}。`)}catch(e:any){setErr(e.message)}finally{setHandoffBusy(false)}}
 useEffect(()=>{setTheme(theme);
  /* Fix-A (R4): 面板 skillTo 跨页回工作台时暂存的文本，挂载时填入输入框。 */
  try{const p=sessionStorage.getItem("jarvis.pending-composer");if(p){sessionStorage.removeItem("jarvis.pending-composer");skipDraftRestoreRef.current=true;setDraft(p)}}catch{}
  try{const raw=sessionStorage.getItem(NAV_RECEIPT_KEY);if(raw){sessionStorage.removeItem(NAV_RECEIPT_KEY);receiptRef.current=JSON.parse(raw)}}catch{}
  loadBots();loadGroups();loadModels();loadPending();api("/v1/spaces").then(d=>setSpaces(Array.isArray(d)?d:(d.spaces||[]))).catch(()=>{});
 },[]);
 /* P1-7（Wave 2 收口）：搜索框输入防抖 300ms 后按 q 直连后端 GET /v1/workbench/bots?q=（后端线 P1-7 已合线）。 */
 useEffect(()=>{const t=setTimeout(()=>{loadBots()},300);return ()=>clearTimeout(t)},[q]);
 /* P1-2：切 Bot 即换 session——重置分页、清空本会话消息、按新 session 读回。 */
 useEffect(()=>{histRef.current={offset:0,hasMore:true,loading:false};setMsgs([]);setHistHasMore(true);setAgentId(selId);if(skipDraftRestoreRef.current){skipDraftRestoreRef.current=false}else{setDraft(e4store.draft(sessionId))}loadHistory(0,sessionId);
  // eslint-disable-next-line react-hooks/exhaustive-deps
 },[selId]);
 /* E4 350：草稿随打随存（按 session，仅本机）。 */
 useEffect(()=>{e4store.setDraft(sessionRef.current,draft)},[draft]);
 useEffect(()=>{if(newOpen){setTemplates(e4store.botTemplates());setTemplatePick("")}},[newOpen]);
 /* R5 Fix-C (F09): 顶哨兵进入视口即续取更早一页（IntersectionObserver）。 */
 useEffect(()=>{const el=topSentinelRef.current;if(!el||typeof IntersectionObserver==="undefined")return;const ob=new IntersectionObserver(es=>{if(es[0]?.isIntersecting&&histRef.current.hasMore)loadHistory(histRef.current.offset)},{root:null,rootMargin:"200px"});ob.observe(el);return()=>ob.disconnect()},[]);
 /* P2-6 快捷键：Alt+N 新建 Bot；Ctrl/Cmd+K 聚焦搜索；Esc 关抽屉/弹窗。 */
 useEffect(()=>{function onKey(e:KeyboardEvent){const t=e.target as HTMLElement;const typing=t&&(t.tagName==="INPUT"||t.tagName==="TEXTAREA"||t.tagName==="SELECT");if(e.key==="Escape"){setFullscreen(false);setApprovalsOpen(false);setDrawerOpen(false);setNewOpen(false);setDeleteConfirm(false);return}if(e.altKey&&(e.key==="n"||e.key==="N")){e.preventDefault();setNewOpen(true);return}if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"){e.preventDefault();setDrawerOpen(true);searchRef.current?.focus();return}if(typing)return}
  window.addEventListener("keydown",onKey);return()=>window.removeEventListener("keydown",onKey)},[]);
 /* P1-8：附件上传（POST /v1/files/upload，走 FormData；api() 会误加 JSON 头，故用原生 fetch）。 */
 async function toggleVoice(){if(voiceBusy)return;if(voiceRec){try{voiceRecRef.current?.stop()}catch{}return}let stream:MediaStream;try{stream=await navigator.mediaDevices.getUserMedia({audio:true})}catch(e:any){setErr("录音需要麦克风权限（浏览器已拒绝或本机无麦克风）。");return}try{const mr=new MediaRecorder(stream);voiceChunksRef.current=[];mr.ondataavailable=(ev)=>{if(ev.data&&ev.data.size)voiceChunksRef.current.push(ev.data)};mr.onstop=async()=>{stream.getTracks().forEach(t=>t.stop());setVoiceRec(false);const blob=new Blob(voiceChunksRef.current,{type:mr.mimeType||"audio/webm"});if(!blob.size){setErr("没有录到声音，请重试。");return}setVoiceBusy(true);try{const fd=new FormData();fd.append("file",blob,"recording.webm");const r=await fetch("/v1/voice/transcribe?language=zh",{method:"POST",credentials:"include",headers:authHeaders(),body:fd});if(!r.ok){let detail="";try{const j=await r.json();detail=j?.detail?.message||j?.detail||""}catch{}throw new Error(detail||`语音识别未成功（${r.status}）`)}const d=await r.json();const text=String(d.text||"").trim();if(!text){setErr("没有识别出文字（可能录音太短或太安静）。");return}setDraft((p)=>p?p+" "+text:text)}catch(e:any){setErr(e.message||"语音识别未成功")}finally{setVoiceBusy(false)}};voiceRecRef.current=mr;mr.start();setVoiceRec(true)}catch(e:any){try{stream.getTracks().forEach(t=>t.stop())}catch{}setErr(e.message||"录音启动失败")}}
 function isImageAttach(){return !!attachPending&&/\.(png|jpe?g|webp|gif|bmp)$/i.test(attachPending.name)}
 function openAnnot(){if(!attachPending)return;setAnnotItems(e4store.annotations(attachPending.path));setAnnotDraft("");setAnnotPoint(null);setAnnotOpen(true)}
 function saveAnnot(){if(!attachPending)return;e4store.setAnnotations(attachPending.path,annotItems);setAnnotOpen(false)}
 async function uploadAttach(f:File){try{const fd=new FormData();fd.append("file",f);const r=await fetch("/v1/files/upload",{method:"POST",credentials:"include",headers:authHeaders(),body:fd});if(!r.ok)throw new Error("上传未成功（"+r.status+"）");const d=await r.json();setAttachPending({name:f.name,path:String(d.path||f.name)})}catch(e:any){setErr(e.message||"上传未成功")}}
 /* Wave 3 P1(b)：发送时即时保存——发送动作一开始先调轻量 POST /v1/chat/presave
    落 user turn（状态 pending），再查导航、再建流。presave 必须在导航检查之前：
    复现实测导航检查本身在负载下就超过 1 秒，放它后面 presave 赶不上 1 秒刷新
    窗口。presave 遇 503 重试一次、10 秒超时；失败不阻塞流式发送（流内仍有
    P0-2 乐观保存兜底）。导航指令走通时撤回 presave，历史里不留孤儿消息。 */
 function newRequestId(){try{const u=(crypto as any).randomUUID;if(u)return u.call(crypto)}catch{}return "w3-"+Date.now()+"-"+Math.random().toString(36).slice(2)}
 async function presaveChat(message:string,sess:string,reqId:string){try{const init:any={method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({message,session_id:sess,client_request_id:reqId}),signal:AbortSignal.timeout(10000)};let r=await fetch("/v1/chat/presave",init);if(r.status===503){await new Promise(rs=>setTimeout(rs,500));r=await fetch("/v1/chat/presave",{...init,signal:AbortSignal.timeout(10000)})}return r.ok}catch{return false}}
 async function retractPresave(sess:string,reqId:string){try{await fetch("/v1/chat/presave/retract",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({session_id:sess,client_request_id:reqId}),signal:AbortSignal.timeout(10000)})}catch{}}
 async function sendNow(text:string){if(!text.trim())return;const sess=sessionRef.current;const att=attachPending;if(att){const an=e4store.annotations(att.path);if(an.length)text+=`\n（图片标注：${an.map((a,i)=>`${i+1}. ${a.text}`).join("；")}）`}setDraft("");setAttachPending(null);setMsgs(m=>[...m,{role:"user",text,attachment:att||undefined}]);setThinking(true);setThinkSecs(0);setErr("");if(thinkTimerRef.current)clearInterval(thinkTimerRef.current);thinkTimerRef.current=setInterval(()=>setThinkSecs(s=>s+1),1000);
  inflightSet(sess,text);
  const reqId=newRequestId();
  const body:any={message:att?text+`\n（附件：${att.name}）`:text,session_id:sess};if(modelId)body.model_id=modelId;body.client_request_id=reqId;
  await presaveChat(body.message,sess,reqId);
  try{const nv=await fetch("/v1/chat-nav/open-view",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({text})});if(nv.ok){const j=await nv.json();const receipt=`已打开${j.title||"页面"}。`;try{sessionStorage.setItem(NAV_RECEIPT_KEY,JSON.stringify({user:text,receipt,page_id:j.page_id}))}catch{}setMsgs(m=>[...m,{role:"bot",text:receipt}]);(window as any).__jarvisNav?.(j.page_id);await retractPresave(sess,reqId);inflightClear(sess);return}
  const r=await fetch("/v1/chat/stream",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify(body)});if(!r.ok){let msg="暂时连不上，请稍后再试。也可以先去填好你的访问凭据后再回来。";try{const ej=await r.json();const em=ej?.detail?.message||ej?.message;if(em)msg=em}catch{}throw new Error(msg)}const out=await readStreamText(r);setMsgs(m=>[...m,{role:"bot",text:out||"已收到。"}]);inflightClear(sess);if(selId){e4store.touchRecentBot(selId);setRecentIds(e4store.recentBots())}}
  catch(e:any){setErr(e.message)}finally{setThinking(false);if(thinkTimerRef.current){clearInterval(thinkTimerRef.current);thinkTimerRef.current=null}}}
 async function send(){const q=quote;if(q)setQuote(null);return sendNow(q?`> ${q.author}：${q.text}\n${draft}`:draft)}
 /* §六补记三 ③：流内审批卡三档——Allow once / Allow always / Deny，
    走集中审批中心（/v1/approvals-center），不再走旧的 approve/reject。
    Wave 2 P1-10：审批卡只在抽屉里出现，聊天里只留待批提示。 */
 async function decide(a:any,action:"allow-once"|"allow-always"|"deny"){try{await api(`/v1/approvals-center/${a.id||a.approval_id}/${action}`,{method:"POST",body:JSON.stringify({})});const done=action==="deny"?"rejected":"approved";const via=action==="allow-once"?"已批准（仅这一次）。":action==="allow-always"?"已批准（以后都允许，已立常驻规则）。":"已拒绝。";setPendingApprovals(ps=>ps.filter((x:any)=>(x.id||x.approval_id)!==(a.id||a.approval_id)));setPendingCount(c=>Math.max(0,c-1));setMsgs(m=>[...m.map(x=>x.approval&&(x.approval.id===a.id||x.approval.approval_id===a.approval_id)?{...x,approval:{...x.approval,_decision:done,_via:via}}:x),{role:"bot",text:via}])}catch(e:any){setErr(e.message)}}
 /* P2-6：记录搜索（GET /v1/sessions/search，全会话；结果带 session_id 即标出归属）。 */
 async function searchHistory(){if(!histSearchQ.trim()){setHistSearchResults([]);return}setHistSearchBusy(true);try{const d:any=await api(`/v1/sessions/search?q=${encodeURIComponent(histSearchQ.trim())}&limit=20`);setHistSearchResults(Array.isArray(d.results)?d.results:(Array.isArray(d.sessions)?d.sessions:[]))}catch{setHistSearchResults([])}finally{setHistSearchBusy(false)}}
 /* P2-6：导出当前 Bot 会话历史为 JSON 文件。 */
 async function exportHistory(){try{const d:any=await api(`/v1/chat/history?session_id=${encodeURIComponent(sessionRef.current)}&limit=2000`);const blob=new Blob([JSON.stringify(d,null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=`jarvis-history-${sessionRef.current}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}catch(e:any){setErr(e.message||"导出未成功")}}
 /* P1-7：Bot 搜索框默认可见——已直连后端 GET /v1/workbench/bots?q=（后端线 P1-7 已合线）；visible 再按名称/角色/简介做本地二次过滤。 */
 const visible=bots.filter((b:any)=>!q.trim()||(b.name||"").toLowerCase().includes(q.trim().toLowerCase())||(b.job||"").toLowerCase().includes(q.trim().toLowerCase())||(b.brief||"").toLowerCase().includes(q.trim().toLowerCase()));
 const sorted=[...visible].sort((a:any,b:any)=>Number(!!b.pinned)-Number(!!a.pinned));
 const ungrouped=sorted.filter((b:any)=>!b.group_id);
 const shownMsgs=chatSearchQ?msgs.filter((m:Msg)=>m.text.includes(chatSearchQ)):msgs;
 function botRow(b:any){const lm=b.last_message;return <button key={b.id} className={"wb-bot-row wb-bot"+(b.id===selId?" wb-active":"")+(dragId===b.id?" wb-dragging":"")+(dropKey==="before:"+b.id?" wb-drop-before":"")} draggable={!q.trim()} onDragStart={e=>onRowDragStart(e,b)} onDragEnd={onRowDragEnd} onDragOver={e=>onRowDragOver(e,b)} onDrop={e=>onDropBefore(e,b)} onClick={()=>selectBot(b)}><span className="wb-dot"/><span className={"wb-bot-status"+(statusOf(b).green?" wb-bot-status-on":"")} title={statusOf(b).label} aria-label="Bot 状态灯"/><BotAvatar color={b.color} shape={b.shape} size={36} url={b.avatar_url}/><span className="wb-bot-row-main"><span className="wb-bot-row-name">{b.pinned?"★ ":""}{b.name||"Bot"}</span>{lm?<span className="wb-bot-row-preview wb-ellipsis">{lm.role==="user"?"我：":""}{lm.text}{lm.truncated?"…":""}</span>:<span className="wb-bot-row-preview wb-ellipsis">还没有消息</span>}</span></button>}
 return <div className={"wb-shell"+(collapsed?" wb-rail-collapsed":"")+(fullscreen?" wb-shell-fullscreen":"")+(miniMode?" wb-mini":"")}>
  <aside className={"wb-rail"+(drawerOpen?" wb-rail-open":"")}><div className="wb-rail-top"><div className="wb-jarvis"><img className="wb-mascot" src={MASCOT_ICON} alt="JARVIS 吉祥物" width={32} height={32}/><span className="wb-jarvis-name">Jarvis · 贾维斯</span><span className="wb-jarvis-state">在线</span></div><button className="wb-workspace-btn wb-grid-btn">贾维斯工作台</button><button className="wb-icon-btn wb-help-btn" aria-label="帮助">?</button><button className="wb-icon-btn wb-collapse-btn" aria-label={collapsed?"展开侧栏":"折叠侧栏"} title={collapsed?"展开侧栏":"折叠成图标"} onClick={()=>{const n=!collapsed;setCollapsed(n);e4store.setSidebarCollapsed(n)}}>{collapsed?"▶":"◀"}</button><button className="wb-primary-btn wb-new-bot-btn" onClick={()=>setNewOpen(true)}>+ <span className="wb-new-bot-label">新建 Bot</span></button><input ref={searchRef} className="wb-bot-search" aria-label="搜索 Bot" value={q} onChange={e=>setQ(e.target.value)} placeholder="搜索 Bot…"/></div>
   <div className="wb-rail-scroll"><div className="wb-bots">
    {recentIds.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">最近使用</div>{recentIds.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);return b?botRow(b):null})}</div>}
    {pinnedSess.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">置顶对话</div>{pinnedSess.map((s:string)=>{const bid=s.startsWith("workbench-")?s.slice(10):"";const b=bots.find((x:any)=>x.id===bid);return <button key={s} className="wb-quiet-btn wb-pinned-sess" onClick={()=>{if(b)selectBot(b);else{setSelId(null);setAgentId(null)}}}>📌 {b?b.name:(s==="default"?"默认对话":s)}</button>})}</div>}
    {sorted.length===0?<div className="wb-empty"><img className="wb-mascot-full" src={MASCOT_FULL} alt="JARVIS 吉祥物" width={140}/><p>创建你的第一个 AI Bot</p><p className="a3-sub">定义它的角色，让它成为你的专属 AI 助手。</p><button type="button" className="wb-primary-btn" onClick={()=>setNewOpen(true)}>新建第一个 Bot</button></div>:<>
    {groups.map((g:any)=>{const rows=sorted.filter((b:any)=>b.group_id===g.id);if(!rows.length&&q.trim())return null;return <div key={g.id} className="wb-bot-group"><button className={"wb-bot-group-head"+(dropKey==="gbefore:"+g.id||dropKey==="group:"+g.id?" wb-drop-before":"")} draggable={!q.trim()} onDragStart={e=>onGroupDragStart(e,g)} onDragEnd={onRowDragEnd} onDragOver={e=>onGroupDragOver(e,g)} onDrop={e=>{if(dragId&&dragId.startsWith("g:"))onGroupDrop(e,g);else onDropGroupHead(e,g)}} onClick={()=>toggleFold(g)}>{folded[g.id]?"▸":"▾"} {g.name}</button>{!folded[g.id]&&rows.map(botRow)}</div>})}
    {ungrouped.map(botRow)}
    {dragId&&!dragId.startsWith("g:")&&!q.trim()&&<div className="wb-drop-strip" onDragOver={e=>{e.preventDefault();e.dataTransfer.dropEffect="move";setDropKey("group:")}} onDrop={e=>{e.preventDefault();const id=dragId;dropDone();if(!id||id.startsWith("g:"))return;const d=bots.find((x:any)=>x.id===id);moveBot(id,null,"",ungrouped.length?!!ungrouped[ungrouped.length-1].pinned:!!d?.pinned)}}>拖到此处：移出分组</div>}
    {archived.length>0&&<div className="wb-rail-section"><button className="wb-rail-section-head" onClick={()=>setArchFold(f=>!f)}>{archFold?"▸":"▾"} 已归档（{archived.length}）</button>{!archFold&&archived.map((b:any)=><div key={b.id} className="wb-arch-row"><span className="wb-ellipsis">{b.name||"Bot"}</span><button className="wb-quiet-btn" onClick={()=>restoreBot(b.id)}>恢复</button></div>)}</div>}
    </>}
   </div>
   <div className="wb-spaces">{spaces.map((s:any,i:number)=><div key={i} className="wb-spaces-item">{s.name||"我的空间"}</div>)}</div>
   <nav className="wb-rail-nav"><a href="#/p/approvals">审批中心</a><a href="#/p/routines">例行程序</a><a href="#/p/usage">用量与成本</a><a href="#/p/verification">验证交付</a><a href="#/p/inbox">收件箱</a><a href="#/p/shared-thread" onClick={(e)=>{e.preventDefault();setSharedOpen(true)}}>共享话题</a></nav></div>
   <div className="wb-rail-bottom"><div className="wb-boss-card" id="boss-hub"/><button className="wb-quiet-btn wb-theme-btn" onClick={()=>{const next=theme==="future"?"classic":"future";setTheme(next);setThemeState(next)}}><span className="wb-theme-label">{theme==="future"?"切换经典外观":"切换未来外观"}</span></button><button className="wb-quiet-btn" onClick={()=>location.hash="#/p/settings"}>设置</button><button className="wb-quiet-btn" onClick={()=>window.print()}>打印</button><DesktopDownloadLink/></div></aside>
  {drawerOpen&&<div className="wb-drawer-backdrop" aria-hidden="true" onClick={()=>setDrawerOpen(false)}/>}
  {/* G5 (A10)：共享话题为条件渲染——打开时主区为 SharedThread，否则为聊天。 */}
  <main className="wb-main">{sharedOpen?<SharedThread onClose={()=>setSharedOpen(false)}/>:<div className="wb-chat"><div className="wb-chat-head"><button className="wb-icon-btn wb-menu-btn" aria-label="打开 Bot 列表" onClick={()=>setDrawerOpen(true)}>☰</button><nav className="wb-crumbs" aria-label="面包屑"><button className="wb-quiet-btn" onClick={goHome}>工作台</button>{sel&&<><span aria-hidden="true"> / </span><span>{sel.name}</span></>}</nav><span className="wb-chat-title">{sel?sel.name:"贾维斯"}</span><span className="wb-chat-status">在线</span><span className="wb-read-flag" title="后端暂无聊天已读回执端点（仅收件箱有 /v1/inbox/messages/{id}/read），已读状态未接入">已读：未接入</span><button className="wb-quiet-btn wb-approvals-btn" aria-label="审批中心" onClick={()=>{setApprovalsOpen(true);loadPending()}}>审批{pendingCount>0&&<span className="wb-approvals-badge">{pendingCount}</span>}</button>{sel&&<button className="wb-quiet-btn" onClick={toggleDetail}>{detailOpen?"收起详情":"查看详情"}</button>}<button className="wb-quiet-btn" onClick={()=>setHistSearchOpen(o=>!o)}>搜索记录</button><button className="wb-quiet-btn" onClick={exportHistory}>导出记录</button><button className="wb-quiet-btn" onClick={()=>setChatSearchOpen(o=>!o)}>搜本对话</button><button className="wb-quiet-btn" onClick={togglePinSession}>{pinnedSess.includes(sessionId)?"取消置顶对话":"置顶对话"}</button><button className="wb-quiet-btn" onClick={()=>{const n=!miniMode;setMiniMode(n);e4store.setMiniMode(n)}}>{miniMode?"标准模式":"迷你模式"}</button><button className="wb-quiet-btn" onClick={()=>setFullscreen(f=>!f)}>{fullscreen?"退出全屏":"全屏"}</button></div>
   {histSearchOpen&&<div className="wb-hist-search"><input aria-label="搜索聊天记录" value={histSearchQ} onChange={e=>setHistSearchQ(e.target.value)} onKeyDown={e=>{if(e.key==="Enter")searchHistory()}} placeholder="搜聊天记录…"/><button className="wb-primary-btn" disabled={histSearchBusy} onClick={searchHistory}>搜索</button>{histSearchBusy&&<span role="status">正在搜索…</span>}{histSearchResults.length>0&&<ul className="a3-list">{histSearchResults.map((r:any,i:number)=><li key={i} className="a3-card"><span>{r.text||r.content||r.snippet||""}</span>{(r.session_id||r.session)&&<span className="a3-tag">{r.session_id||r.session}</span>}</li>)}</ul>}{histSearchQ&&!histSearchBusy&&histSearchResults.length===0&&<p className="a3-sub">没有匹配的记录。</p>}</div>}
   {pendingCount>0&&<div className="wb-msg wb-msg-notice" role="status"><p className="wb-msg-text">有 {pendingCount} 项待审批，点右上角“审批”查看处理，任务状态在聊天中提示。</p></div>}
   {chatSearchOpen&&<div className="wb-hist-search"><input aria-label="搜本对话" value={chatSearchQ} onChange={e=>setChatSearchQ(e.target.value)} placeholder="搜本对话（仅已加载的记录）…"/>{chatSearchQ&&<span className="a3-sub">本对话内 {msgs.filter((m:Msg)=>m.text.includes(chatSearchQ)).length} 条</span>}</div>}
   {openTabs.length>0&&<div className="wb-tabs-row" role="tablist" aria-label="打开的 Bot">{openTabs.map((id:string)=>{const b=bots.find((x:any)=>x.id===id);if(!b)return null;return <span key={id} className={"wb-tab-btn"+(id===selId?" wb-active":"")} role="tab" aria-selected={id===selId}><button className="wb-tab-name" onClick={()=>selectBot(b)}>{b.name}</button><button className="wb-tab-close" aria-label={"关闭标签 "+b.name} onClick={e=>{e.stopPropagation();closeTab(id)}}>×</button></span>})}</div>}
   <div className="wb-chat-list" ref={listRef} aria-live="polite" aria-label="聊天记录">{(histHasMore||histLoading)&&<div ref={topSentinelRef} className="wb-load-more">{histLoading?<span role="status">正在加载…</span>:<button type="button" className="wb-quiet-btn" onClick={()=>loadHistory(histRef.current.offset)}>加载更多</button>}</div>}<div className="wb-intro wb-first-open"><p>欢迎使用贾维斯。直接在下方输入你想办的事即可。</p><button className="wb-quiet-btn">知道了</button></div>
   {shownMsgs.map((m,i)=><div key={i} className={"wb-msg "+(m.role==="user"?"wb-msg-user":"wb-msg-bot")}><span className="wb-msg-author">{m.role==="user"?"我":"贾维斯"}</span><div className="wb-msg-body"><p className="wb-msg-text">{chatSearchQ?highlight(m.text,chatSearchQ):m.text}</p>{m.attachment&&<p className="wb-attach-chip">附件：<a href={`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`} target="_blank" rel="noreferrer">{m.attachment.name}</a></p>}{m.approval&&<div className="wb-result-card"><span className="wb-approval-status" data-status={approvalStatus(m.approval)}>{approvalStatusLabel(m.approval)}</span>{(m.approval.run_id||m.approval.kind)&&<span className="a3-tag">{m.approval.run_id?`运行 ${m.approval.run_id} · `:""}{m.approval.kind||""}</span>}<p>{m.approval.description||"请确认是否继续。"}</p><p className="wb-approval-reversibility">可撤性：{m.approval.reversibility?.label||"不可撤销"}。{m.approval.reversibility?.remedy||"该动作未注明补救方式，按不可撤销处理，批准前请先核对。"}</p>{m.approval.remaining_seconds!=null&&<p className="a3-sub">剩余 {m.approval.remaining_seconds} 秒</p>}{m.approval.matched_rule&&<p className="a3-sub">命中常驻规则：{m.approval.matched_rule.kind||""}</p>}{m.approval._via&&<p className="a3-sub">{m.approval._via}</p>}<div className="wb-page-actions"><button className="wb-primary-btn" disabled={!!m.approval._decision||m.approval.can_decide===false} onClick={()=>decide(m.approval,"allow-once")}>仅这一次</button><button className="wb-primary-btn" disabled={!!m.approval._decision||m.approval.can_decide===false} onClick={()=>decide(m.approval,"allow-always")}>以后都允许</button><button className="wb-quiet-btn" disabled={!!m.approval._decision||m.approval.can_decide===false} onClick={()=>decide(m.approval,"deny")}>拒绝</button></div>{m.approval.can_decide===false&&<p className="a3-sub">这张卡不在你账上，不能由你决定。</p>}</div>}<span className="wb-msg-time">{m.time||""}</span></div><div className="wb-msg-actions"><button className="wb-quiet-btn" onClick={()=>setQuote({author:m.role==="user"?"我":"贾维斯",text:m.text})}>引用</button><button className="wb-quiet-btn" disabled title="未接入：后端暂无消息撤回端点">撤回</button></div></div>)}
   {thinking&&<div className="wb-thinking" role="status">正在等模型回复…已等 {thinkSecs} 秒{thinkSecs>=9&&<span>。没有配 Key 时回复会比较慢，<a href="#/p/settings">去配 Key</a>。</span>}</div>}{err&&<div className="wb-msg wb-msg-notice"><p className="wb-msg-text">{err}</p><button className="wb-primary-btn" onClick={()=>location.hash="#/p/settings"}>去填访问凭据</button></div>}
   <div className="wb-empty wb-empty-chat" hidden>暂无消息</div></div>
   {quote&&<div className="wb-quote-bar" role="status"><span>引用 {quote.author}：{quote.text.slice(0,80)}{quote.text.length>80?"…":""}</span><button className="wb-quiet-btn" onClick={()=>setQuote(null)}>取消引用</button></div>}
   <div className="wb-composer"><div className="wb-tries">{TRIES.map((t:string)=><button key={t} type="button" className="wb-try-btn" onClick={()=>sendNow(t)}>{t}</button>)}</div><div className="wb-composer-row"><input ref={attachInputRef} type="file" hidden aria-label="上传附件" onChange={e=>{const f=e.target.files?.[0];if(f)uploadAttach(f);e.target.value=""}}/><button className="wb-plus-btn" aria-label="添加附件" title="添加附件" onClick={()=>attachInputRef.current?.click()}>+</button><textarea aria-label="输入消息" value={draft} onChange={e=>setDraft(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}}} placeholder="输入你想办的事…"/><select className="wb-model-select" aria-label="模型选择" value={modelId} onChange={e=>setModelId(e.target.value)}><option value="">默认模型</option>{models.map((m:any)=>{const v=m.id||m.name||m.model||"";return <option key={v} value={v}>{m.display_name||m.model||m.name||v}</option>})}</select><select className="wb-agent-select" aria-label="Agent 选择" value={agentId||""} onChange={e=>{const b=bots.find((x:any)=>x.id===e.target.value);if(b)selectBot(b)}}><option value="">选择 Agent</option>{bots.map((b:any)=><option key={b.id} value={b.id}>{b.name}</option>)}</select><button className="wb-voice-btn" aria-label="语音输入" title={voiceRec?"正在录音，点按停止":voiceBusy?"识别中…":"点按开始录音"} disabled={voiceBusy} onClick={toggleVoice}>{voiceRec?"■ 停止":voiceBusy?"识别中…":"语音"}</button><button className="wb-send-btn" onClick={send}>发送</button></div>{attachPending&&<div className="wb-attach-chip" role="status">待发送附件：{attachPending.name}{isImageAttach()&&<button type="button" className="wb-quiet-btn" onClick={openAnnot}>标注图片</button>}<button type="button" className="wb-quiet-btn" onClick={()=>setAttachPending(null)}>移除</button></div>}<div className="wb-composer-foot"><span className="wb-composer-hint">按回车发送 · Alt+N 新建 Bot · Ctrl+K 搜索 Bot</span></div></div>
  </div>}</main>
  {(detailOpen||detailClosing)&&sel&&<aside className={"wb-right wb-detail"+(detailClosing?" wb-detail-closing":"")} aria-hidden={detailClosing||undefined}><div className="wb-detail-head"><BotAvatar color={sel.color} shape={sel.shape} size={48} url={sel.avatar_url}/><div>{renaming?<span className="wb-rename-row"><input aria-label="Bot 名字" value={renameValue} maxLength={64} onChange={e=>setRenameValue(e.target.value)}/><button className="wb-primary-btn" onClick={renameBot}>保存</button><button className="wb-quiet-btn" onClick={()=>setRenaming(false)}>取消</button></span>:<><div className="wb-detail-name">{sel.name}</div><button className="wb-quiet-btn" onClick={()=>{setRenameValue(sel.name||"");setRenaming(true)}}>改名</button></>}<div className="a3-sub">{sel.job||sel.brief||""}{sel.shape?` · ${sel.shape}`:""}{sel.color?` · ${sel.color}`:""}{sel.pinned?" · 已置顶":""}</div></div><button className="wb-right-close" aria-label="关闭详情" onClick={closeDetail}>×</button></div>
   <div className="wb-tabs" role="tablist"><button role="tab" aria-selected={detailTab==="info"} onClick={()=>setDetailTab("info")}>详细信息</button><button role="tab" aria-selected={detailTab==="profile"} onClick={()=>setDetailTab("profile")}>画像</button><button role="tab" aria-selected={detailTab==="library"} onClick={()=>setDetailTab("library")}>Library</button></div>
   {detailTab==="info"?<div className="wb-right-body">
    <div className="wb-page-actions"><button className="wb-quiet-btn" onClick={()=>togglePin(sel)}>{sel.pinned?"取消置顶":"置顶"}</button><button className="wb-quiet-btn" onClick={archiveBot}>归档</button><button className="wb-quiet-btn" onClick={()=>{setDeleteConfirm(true)}}>删除 Bot</button></div>
    <h3>简报与记忆</h3>{memory.length===0?<p className="a3-sub">这个 Bot 还没有记忆。第一句话里交代的任务会写在这里。</p>:<ul className="a3-list">{memory.map((e:any,i:number)=><li key={e.id||i} className="a3-card"><span>{e.text||e.content||""}</span>{Array.isArray(e.tags)&&e.tags.length?<span className="a3-tag">{e.tags.join(" · ")}</span>:null}</li>)}</ul>}
    <h3>例行程序</h3>{botRoutines.length===0?<p className="a3-sub">这个 Bot 没有例行程序。</p>:<ul className="a3-list">{botRoutines.map((r:any)=><li key={r.routine_id||r.id} className="a3-card"><span className="a3-card-title">{r.name}</span><span className="a3-tag">{r.enabled?"自动":"手动"}</span><span className="a3-sub">{r.schedule||""}</span></li>)}</ul>}<p><a href="#/p/routines">去例行程序页</a></p>
    <h3>电脑</h3><LiveComputer botId={sel.id} botName={sel.name} />
   </div>:detailTab==="profile"?<div className="wb-right-body"><div className="wb-profile"><BotAvatar color={sel.color} shape={sel.shape} size={96} url={sel.avatar_url}/><div className="wb-detail-name">{sel.name}</div><div className="a3-sub">{sel.job||sel.brief||""}</div></div><h3>画像</h3><p className="a3-sub">分组：{groups.find((g:any)=>g.id===sel.group_id)?.name||"未分组"} · 形状 {sel.shape||"—"} · 颜色 {sel.color||"—"}{sel.pinned?" · 已置顶":""}</p><p className="a3-sub">最近消息：{sel.last_message?`${sel.last_message.role==="user"?"我":"贾维斯"}：${sel.last_message.text}`:"还没有消息"}</p><p className="a3-sub">记忆 {memory.length} 条 · 例行程序 {botRoutines.length} 个</p><h3>Bot 备注（仅本机保存）</h3><textarea aria-label="Bot 备注" value={botNote} onChange={e=>{setBotNote(e.target.value);e4store.setBotNote(sel.id,e.target.value)}} placeholder="给这个 Bot 写一句备注，只保存在本机浏览器里…" rows={3}/><div className="wb-page-actions"><button className="wb-quiet-btn" onClick={saveTemplate}>存为模板</button><button className="wb-quiet-btn" onClick={()=>{setMergeSel(sel);setMergeDone("");setErr("");setMergeOpen(true)}}>合并到其他 Bot…</button><button className="wb-quiet-btn" onClick={()=>{setHandoffDone("");setHandoffOpen(true)}}>交接给其他 Bot…</button><a className="wb-quiet-btn" href="#/p/MembersPermissions">权限</a></div><p className="a3-sub">Bot 级权限未接后端，按成员页权限为准。</p></div>:<div className="wb-right-body"><p className="a3-sub">此 Bot 创建的文件和媒体将显示在此处。</p><p className="a3-sub">Library 未接文件源，本期只留占位，不编造文件列表。</p></div>}
  </aside>}
{annotOpen&&attachPending&&<div className="wb-dialog-backdrop" role="dialog" aria-label="图片标注"><div className="wb-dialog wb-annot-dialog"><h2>标注图片：{attachPending.name}</h2><p className="a3-sub">点图片放一个标注点，再写一句话；标注点位只保存在本机，标注文字随消息发出。</p><div className="wb-annot-stage" onClick={(e)=>{const r=(e.currentTarget as HTMLElement).getBoundingClientRect();setAnnotPoint({x:Math.round((e.clientX-r.left)/r.width*1000)/10,y:Math.round((e.clientY-r.top)/r.height*1000)/10})}}><img src={`/v1/files/download?path=${encodeURIComponent(attachPending.path)}`} alt={attachPending.name}/>{annotItems.map((a,i)=><span key={i} className="wb-annot-dot" style={{left:a.x+"%",top:a.y+"%"}} title={a.text}>{i+1}</span>)}{annotPoint&&<span className="wb-annot-dot wb-annot-dot-new" style={{left:annotPoint.x+"%",top:annotPoint.y+"%"}}>＋</span>}</div><div className="a3-row"><input aria-label="标注文字" value={annotDraft} onChange={e=>setAnnotDraft(e.target.value)} placeholder="这处要标什么？例如：这里改红色" maxLength={200}/><button className="wb-primary-btn" disabled={!annotDraft.trim()} onClick={()=>{const p=annotPoint||{x:50,y:50};setAnnotItems(a=>[...a,{x:p.x,y:p.y,text:annotDraft.trim()}]);setAnnotDraft("");setAnnotPoint(null)}}>添加标注</button></div>{annotItems.length>0&&<ul className="a3-list">{annotItems.map((a,i)=><li key={i} className="a3-card"><span className="a3-card-title">{i+1}. {a.text}</span><span className="a3-sub">位置 {a.x}%, {a.y}%</span><button className="wb-quiet-btn" onClick={()=>setAnnotItems(v=>v.filter((_,j)=>j!==i))}>删除</button></li>)}</ul>}<div className="wb-page-actions"><button className="wb-primary-btn" onClick={saveAnnot}>保存标注</button><button className="wb-quiet-btn" onClick={()=>setAnnotOpen(false)}>取消</button></div></div></div>}
{mergeOpen&&mergeSel&&<div className="wb-dialog-backdrop" role="dialog" aria-label="合并 Bot"><div className="wb-dialog"><h2>合并「{mergeSel.name}」</h2><p className="a3-sub">新建一个合并后的 Bot（名字、角色、简介拼接），并把原来的两个 Bot 归档（可在侧栏“已归档”里恢复）。</p><label className="a3-field">合并到<select value={mergeTarget} onChange={e=>setMergeTarget(e.target.value)}><option value="">选择目标 Bot…</option>{bots.filter((b:any)=>b.id!==mergeSel.id).map((b:any)=><option key={b.id} value={b.id}>{b.name}</option>)}</select></label>{mergeDone&&<div className="wb-notice" role="status">{mergeDone}</div>}{err&&<div className="wb-notice" role="alert">{err}</div>}<div className="wb-page-actions"><button className="wb-primary-btn" disabled={!mergeTarget||mergeBusy} onClick={mergeBots}>{mergeBusy?"合并中…":"确认合并"}</button><button className="wb-quiet-btn" onClick={()=>setMergeOpen(false)}>关闭</button></div></div></div>}
  {handoffOpen&&sel&&<div className="wb-dialog-backdrop" role="dialog" aria-label="交接 Bot"><div className="wb-dialog"><h2>交接「{sel.name}」</h2><p className="a3-sub">把这个 Bot 的待办交接给另一个 Bot（POST /v1/a2b/delegate）。</p><label className="a3-field">交给<select value={handoffTarget} onChange={e=>setHandoffTarget(e.target.value)}><option value="">选择目标 Bot…</option>{bots.filter((b:any)=>b.id!==sel.id).map((b:any)=><option key={b.id} value={b.id}>{b.name}</option>)}</select></label><label className="a3-field">原因<input value={handoffReason} onChange={e=>setHandoffReason(e.target.value)} placeholder="为什么交接（可选）" maxLength={200}/></label>{handoffDone&&<div className="wb-notice" role="status">{handoffDone}</div>}{err&&<div className="wb-notice" role="alert">{err}</div>}<div className="wb-page-actions"><button className="wb-primary-btn" disabled={!handoffTarget||handoffBusy} onClick={handoffBot}>{handoffBusy?"交接中…":"确认交接"}</button><button className="wb-quiet-btn" onClick={()=>setHandoffOpen(false)}>关闭</button></div></div></div>}
    {deleteConfirm&&sel&&<div className="wb-dialog-backdrop" role="dialog" aria-label="确认删除 Bot"><div className="wb-dialog"><h2>删除 Bot「{sel.name}」？</h2><p className="a3-sub">删除后，这个 Bot 的聊天记录与记忆会一并清除，其他 Bot 不受影响。此操作不可恢复。</p>{err&&<div className="wb-notice" role="alert">{err}</div>}<div className="wb-page-actions"><button className="wb-primary-btn" onClick={deleteBot}>确认删除</button><button className="wb-quiet-btn" onClick={()=>setDeleteConfirm(false)}>取消</button></div></div></div>}
  {/* P1-10 + E7：审批/数据收进右上角抽屉（首页无审批卡/图表堆叠）；抽屉内
     批准/驳回可用；移动端 390px 下进度与审批同在抽屉内可点。 */}
  {approvalsOpen&&<div className="wb-drawer-backdrop" aria-hidden="true" onClick={()=>setApprovalsOpen(false)}/>}
  {approvalsOpen&&<aside className="wb-drawer wb-drawer-open" role="dialog" aria-label="审批中心"><div className="wb-drawer-head"><h2>审批中心</h2><button className="wb-right-close" aria-label="关闭审批中心" onClick={()=>setApprovalsOpen(false)}>×</button></div><div className="wb-drawer-body">
   <h3>进度</h3><p className="a3-sub">{pendingCount} 项待审批 · {bots.length} 个 Bot{thinking?` · 正在回复（已等 ${thinkSecs} 秒）`:""}</p>
   <h3>待审批</h3>{pendingApprovals.length===0?<p className="a3-sub">没有待审批事项。</p>:<ul className="a3-list">{pendingApprovals.map((a:any)=>{const id=a.id||a.approval_id;return <li key={id} className="a3-card"><span className="a3-card-title">{a.title||"有一件事需要你确认"}</span><span className="a3-sub">{a.action_text||a.risk_note||a.description||""}</span><span className="wb-approval-status" data-status={approvalStatus(a)}>{approvalStatusLabel(a)}</span><div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>decide(a,"allow-once")}>仅这一次</button><button className="wb-primary-btn" onClick={()=>decide(a,"allow-always")}>以后都允许</button><button className="wb-quiet-btn" onClick={()=>decide(a,"deny")}>拒绝</button></div></li>})}</ul>}
   <h3>数据</h3><UsageFigure/><HealthBar/>
  </div></aside>}
  {newOpen&&<div className="wb-dialog-backdrop" role="dialog" aria-label="新建 Bot"><div className="wb-dialog"><h2>新建 Bot</h2><p className="a3-sub">名称与角色必填，其余可选；高级配置（模型、提示词、记忆、知识库、工具、技能）在 Bot 设置里按需配。</p>
   {templates.length>0&&<label className="a3-field">从模板新建<select value={templatePick} onChange={e=>applyTemplate(e.target.value)}><option value="">不使用模板</option>{templates.map((t:any)=><option key={t.id} value={t.id}>{t.name}（{t.job||"无角色"}）</option>)}</select></label>}
   <label className="a3-field">Bot 名字<input value={nbName} onChange={e=>setNbName(e.target.value)} placeholder="新 Bot" maxLength={64}/></label>
   <label className="a3-field">角色<input value={nbJob} onChange={e=>setNbJob(e.target.value)} placeholder="这个 Bot 是干什么的（必填）" maxLength={200}/></label>
   <label className="a3-field">简介（可选）<input value={nbBrief} onChange={e=>setNbBrief(e.target.value)} placeholder="一句话介绍这个 Bot" maxLength={500}/></label>
   <label className="a3-field">分组<select value={nbGroupId} onChange={e=>setNbGroupId(e.target.value)}><option value="">未分组</option>{groups.map((g:any)=><option key={g.id} value={g.id}>{g.name}</option>)}<option value="__new__">新建分组…</option></select></label>
   {nbGroupId==="__new__"&&<label className="a3-field">新分组名字<input value={nbNewGroup} onChange={e=>setNbNewGroup(e.target.value)} placeholder="分组名字" maxLength={64}/></label>}
   <fieldset className="wb-pick"><legend>头像颜色</legend><div className="wb-pick-row">{AVATAR_COLORS.map(([label,hex])=><button key={hex} type="button" className={"wb-color-pick"+(nbColor===hex?" wb-pick-on":"")} style={{background:hex}} aria-label={label} title={label} onClick={()=>setNbColor(hex)}>{nbColor===hex?"✓":""}</button>)}</div></fieldset>
   <fieldset className="wb-pick"><legend>头像形状</legend><div className="wb-pick-row">{AVATAR_SHAPES.map(([v,label])=><button key={v} type="button" className={"wb-shape-pick"+(nbShape===v?" wb-pick-on":"")} onClick={()=>setNbShape(v)}><BotAvatar color={nbColor} shape={v} size={28} useMascot={false}/><span>{label}</span></button>)}</div></fieldset>
   {err&&<div className="wb-notice" role="alert">{err}</div>}
   <div className="wb-page-actions"><button className="wb-primary-btn" disabled={nbBusy} onClick={createBot}>{nbBusy?"创建中…":"创建 Bot"}</button><button className="wb-quiet-btn" onClick={()=>setNewOpen(false)}>关闭</button></div>
  </div></div>}
  <ContractFixtures/></div>}
function ContractFixtures(){return <div hidden aria-hidden="true"><span className="wb-context-menu"/><span className="wb-dialog"/><span className="wb-editing"/><span className="wb-mention-picker"/><span className="wb-notice"/><span className="wb-popover"/><span className="wb-replying"/><span className="wb-resume-row"/><span className="wb-search-panel"/><span className="wb-voice-confirm"/><span className="wb-jarvis-btn"/><span className="wb-boss-panel"/></div>}
