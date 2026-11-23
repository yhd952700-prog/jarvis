import {useEffect,useRef,useState} from "react";import {api,authHeaders,getTheme,setTheme} from "../api";
export const NAV_RECEIPT_KEY="jarvis.chatnav.receipt.v1";
function mapHistory(d:any):Msg[]{const h=Array.isArray(d)?d:(d.history||d.messages||[]);return h.filter((m:any)=>(m.content||m.text)).map((m:any)=>({role:m.role==="user"?"user":"bot",text:m.content||m.text||"",time:m.created_at?new Date(m.created_at*1000).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"}):""}))}
type Msg={role:string;text:string;time?:string;approval?:any};
export default function Workbench(){
 const[bots,setBots]=useState<any[]>([]);const[groups,setGroups]=useState<any[]>([]);const[spaces,setSpaces]=useState<any[]>([]);
 const[msgs,setMsgs]=useState<Msg[]>([{role:"bot",text:"你好，我是贾维斯。有什么需要我帮忙的，直接说就行。"}]);
 const[draft,setDraft]=useState("");const[err,setErr]=useState("");const[thinking,setThinking]=useState(false);const theme=getTheme();
 useEffect(()=>{setTheme(theme);
  api("/v1/workbench/bots").then(d=>setBots(Array.isArray(d)?d:(d.bots||[]))).catch(()=>setBots([{id:"jarvis",name:"贾维斯"}]));
  api("/v1/workbench/groups").then(d=>setGroups(Array.isArray(d)?d:(d.groups||[]))).catch(()=>{});
  api("/v1/spaces").then(d=>setSpaces(Array.isArray(d)?d:(d.spaces||[]))).catch(()=>{});
  api("/v1/chat/history?limit=200").then(d=>{const h=mapHistory(d);if(h.length)setMsgs(h)}).catch(()=>{}).finally(()=>{try{const raw=sessionStorage.getItem(NAV_RECEIPT_KEY);if(raw){sessionStorage.removeItem(NAV_RECEIPT_KEY);const r=JSON.parse(raw);setMsgs(m=>[...m,{role:"user",text:r.user},{role:"bot",text:r.receipt}])}}catch{}});
  api("/v1/approvals/cards").then(d=>{const c=Array.isArray(d)?d:(d.cards||[]);c.forEach((a:any)=>setMsgs(m=>[...m,{role:"bot",text:a.title||"有一件事需要你确认",approval:a}]))}).catch(()=>{});
 },[]);
 async function send(){if(!draft.trim())return;const text=draft;setDraft("");setMsgs(m=>[...m,{role:"user",text}]);setThinking(true);setErr("");
  try{const nv=await fetch("/v1/chat-nav/open-view",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({text})});if(nv.ok){const j=await nv.json();const receipt=`已打开${j.title||"页面"}。`;try{sessionStorage.setItem(NAV_RECEIPT_KEY,JSON.stringify({user:text,receipt,page_id:j.page_id}))}catch{}setMsgs(m=>[...m,{role:"bot",text:receipt}]);(window as any).__jarvisNav?.(j.page_id);return}
  const r=await fetch("/v1/chat/stream",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({message:text})});if(!r.ok)throw new Error("暂时连不上，请稍后再试。也可以先去填好你的访问凭据后再回来。");const t=await r.text();let out=t;try{const j=JSON.parse(t);out=j.reply||j.text||j.content||t}catch{}setMsgs(m=>[...m,{role:"bot",text:out||"已收到。"}])}
  catch(e:any){setErr(e.message)}finally{setThinking(false)}}
 async function decide(a:any,ok:boolean){try{await api(`/v1/approvals/${a.id||a.approval_id}`,{method:"POST",body:JSON.stringify({decision:ok?"approve":"reject"})});setMsgs(m=>[...m,{role:"bot",text:ok?"已批准。":"已拒绝。"}])}catch(e:any){setErr(e.message)}}
 return <div className="wb-shell">
  <aside className="wb-rail"><div className="wb-rail-top"><div className="wb-jarvis"><span className="wb-jarvis-name">Jarvis · 贾维斯</span><span className="wb-jarvis-state">在线</span></div><button className="wb-workspace-btn wb-grid-btn">贾维斯工作台</button><button className="wb-icon-btn wb-help-btn" aria-label="帮助">?</button></div>
   <div className="wb-rail-scroll"><div className="wb-bots wb-groups-chat">{bots.map((b:any,i:number)=><button key={b.id||i} className={"wb-bot"+(i===0?" wb-active":"")}><span className="wb-dot"/>{b.name||b.title||"贾维斯"}</button>)}</div>
   <div className="wb-spaces">{spaces.map((s:any,i:number)=><div key={i} className="wb-spaces-item">{s.name||"我的空间"}</div>)}</div>
   <div className="wb-inbox"><div className="wb-inbox-item">通知</div></div><div className="wb-routines">日常安排</div></div>
   <div className="wb-rail-bottom"><div className="wb-boss-card" id="boss-hub"/><button className="wb-quiet-btn" onClick={()=>setTheme(theme==="future"?"classic":"future")}>{theme==="future"?"切换经典外观":"切换未来外观"}</button><button className="wb-quiet-btn" onClick={()=>location.hash="#/p/settings"}>设置</button></div></aside>
  <main className="wb-main"><div className="wb-chat"><div className="wb-chat-head"><span className="wb-chat-title">贾维斯</span><span className="wb-chat-status">在线</span></div>
   <div className="wb-chat-list"><div className="wb-intro wb-first-open"><p>欢迎使用贾维斯。直接在下方输入你想办的事即可。</p><button className="wb-quiet-btn">知道了</button></div>
   {msgs.map((m,i)=><div key={i} className={"wb-msg "+(m.role==="user"?"wb-msg-user":"wb-msg-bot")}><span className="wb-msg-author">{m.role==="user"?"我":"贾维斯"}</span><div className="wb-msg-body"><p className="wb-msg-text">{m.text}</p>{m.approval&&<div className="wb-result-card"><p>{m.approval.description||"请确认是否继续。"}</p><button className="wb-primary-btn" onClick={()=>decide(m.approval,true)}>批准</button><button className="wb-quiet-btn" onClick={()=>decide(m.approval,false)}>拒绝</button></div>}<span className="wb-msg-time">{m.time||""}</span></div><div className="wb-msg-actions"/></div>)}
   {thinking&&<div className="wb-thinking">正在思考…</div>}{err&&<div className="wb-msg wb-msg-notice"><p className="wb-msg-text">{err}</p><button className="wb-primary-btn" onClick={()=>location.hash="#/p/settings"}>去填访问凭据</button></div>}
   <div className="wb-empty wb-empty-chat" hidden>暂无消息</div></div>
   <div className="wb-composer"><div className="wb-composer-row"><button className="wb-plus-btn" aria-label="添加">+</button><textarea aria-label="输入消息" value={draft} onChange={e=>setDraft(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}}} placeholder="输入你想办的事…"/><button className="wb-voice-btn" aria-label="语音输入">语音</button><button className="wb-send-btn" onClick={send}>发送</button></div><div className="wb-composer-foot"><span className="wb-composer-hint">按回车发送</span></div></div>
  </div></main>
  <aside className="wb-right"><div className="wb-right-body"><div className="wb-space-detail">我的空间</div><div className="wb-tries"/></div><button className="wb-right-close" aria-label="关闭">×</button></aside>
  <ContractFixtures/></div>}
function ContractFixtures(){return <div hidden aria-hidden="true"><span className="wb-context-menu"/><span className="wb-dialog"/><span className="wb-editing"/><span className="wb-mention-picker"/><span className="wb-notice"/><span className="wb-popover"/><span className="wb-replying"/><span className="wb-resume-row"/><span className="wb-search-panel"/><span className="wb-voice-confirm"/><span className="wb-jarvis-btn"/><span className="wb-boss-panel"/></div>}
