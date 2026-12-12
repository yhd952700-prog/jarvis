import {useEffect,useState} from "react";
import {api} from "../lib/api";
import {authHeaders,authFetch} from "../auth";
import {States,EmptyState} from "../lib/ui";
/* G5 (A10) 共享话题：一个话题多个 Bot 参与，话题可在参与者之间交接。
   后端 /v1/threads/shared*（见 src/gateway/shared_threads.py）：
   建话题（参与者名单落盘）、参与者发言（逐条署名）、交接（事件写进
   话题历史 + active_bot 更新 + 审计，不静默改写）。本组件只做展示与
   调用，不编造参与者、发言或交接记录——无数据时如实显示空态。 */
const AVATAR_COLORS=["#2f6fd0","#3d9b4f","#d43d2a","#e8821e","#7a4fd0","#2bb3a3","#c23a8a","#7a4a21"];
function avatarColor(name:string){let h=0;for(const c of name)h=(h*31+c.charCodeAt(0))>>>0;return AVATAR_COLORS[h%AVATAR_COLORS.length]}
function BotDot({name,size,bare}:{name:string;size?:number;bare?:boolean}){const s=size||28;return <span className="wb-avatar" style={{display:"inline-flex",alignItems:"center",justifyContent:"center",width:s,height:s,borderRadius:"50%",background:avatarColor(name),color:"#fff",fontSize:bare?0:Math.round(s*0.45),flexShrink:0}} aria-hidden="true">{bare?"":(name||"?").slice(0,1)}</span>}
function fmtTime(ts:number){if(!ts)return "";try{return new Date(ts*1000).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"})}catch{return ""}}
async function postJson(path:string,body:unknown):Promise<any>{const r=await authFetch(path,{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify(body)});if(!r.ok){let detail="";try{const j=await r.json();detail=j?.detail||""}catch{}throw new Error(detail||`请求未成功（${r.status}），请稍后重试`)}const t=await r.text();try{return JSON.parse(t)}catch{return t}}
export default function SharedThread({onClose}:{onClose?:()=>void}){
 /* 列表不用 useApi：新建后要就地刷新列表并直接打开新话题，整页重载会
    把用户踢回工作台聊天（本组件是条件渲染进来的）。 */
 const[threads,setThreads]=useState<any[]>([]);
 const[listLoading,setListLoading]=useState(true);const[listError,setListError]=useState("");
 async function loadList(){setListLoading(true);setListError("");try{const d:any=await api("/v1/threads/shared");setThreads(d.threads||[])}catch(e:any){setListError(e.message||"未成功，请稍后重试")}finally{setListLoading(false)}}
 useEffect(()=>{loadList()},[]);
 const[selId,setSelId]=useState<string|null>(null);
 const[thread,setThread]=useState<any|null>(null);
 const[loading,setLoading]=useState(false);
 const[title,setTitle]=useState("");const[bots,setBots]=useState("");
 const[speakBot,setSpeakBot]=useState("");const[text,setText]=useState("");
 const[handoffTo,setHandoffTo]=useState("");
 const[busy,setBusy]=useState("");const[msg,setMsg]=useState("");
 async function openThread(id:string){setSelId(id);setLoading(true);setMsg("");try{const d:any=await api(`/v1/threads/shared/${id}`);const t=d.thread;setThread(t);setSpeakBot(t.active_bot||(t.participants||[])[0]||"");setHandoffTo("");setText("")}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setLoading(false)}}
 async function refreshThread(id:string){try{const d:any=await api(`/v1/threads/shared/${id}`);setThread(d.thread)}catch{}}
 async function create(){const names=bots.split(/[,，、\n]/).map(s=>s.trim()).filter(Boolean);if(!names.length){setMsg("先写至少一个参与 Bot 的名字，多个用逗号隔开。");return}setBusy("create");setMsg("");try{const d:any=await postJson("/v1/threads/shared",{title:title.trim(),bot_names:names});const t=d.thread;setMsg(`已创建共享话题：${t.title}。`);setTitle("");setBots("");await loadList();await openThread(t.thread_id)}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function send(){if(!thread||!speakBot){setMsg("先选一个发言的 Bot。");return}if(!text.trim()){setMsg("先写发言内容。");return}setBusy("send");setMsg("");try{await postJson(`/v1/threads/${thread.thread_id}/message`,{bot_name:speakBot,text:text.trim()});setText("");await refreshThread(thread.thread_id);await loadList()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function handoff(){if(!thread||!handoffTo){setMsg("先选要交接给哪个 Bot。");return}setBusy("handoff");setMsg("");try{const d:any=await postJson(`/v1/threads/${thread.thread_id}/handoff`,{to_bot:handoffTo});setThread(d.thread);setSpeakBot(d.thread.active_bot||"");setHandoffTo("");await loadList();setMsg(`已交接给「${d.thread.active_bot}」，交接事件已记进话题历史。`)}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 const participants:string[]=(thread?.participants||[]);
 const others=participants.filter((b:string)=>b!==thread?.active_bot);
 return <section className="wb-page wb-page-sharedthread" data-page="SharedThread"><h1>共享话题</h1><p className="a3-sub">一个话题，多个 Bot 一起聊；话题可以在参与的 Bot 之间交接，交接会记进话题历史，不会悄悄换人。</p>{onClose&&<div className="wb-page-actions"><button className="wb-quiet-btn" onClick={onClose}>返回工作台</button></div>}
 <h2>新建共享话题</h2>
 <label className="a3-field">话题标题<input value={title} onChange={e=>setTitle(e.target.value)} placeholder="例如：询盘跟进" maxLength={200}/></label>
 <label className="a3-field">参与 Bot（多个用逗号隔开）<input value={bots} onChange={e=>setBots(e.target.value)} placeholder="例如：跟单 Bot，报价 Bot" maxLength={500}/></label>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="create"} onClick={create}>{busy==="create"?"创建中…":"创建共享话题"}</button><span role="status">{msg}</span></div>
 <States loading={listLoading} error={listError} empty={!listLoading&&!listError&&threads.length===0}/>
 {threads.length===0&&!listLoading&&!listError&&<EmptyState text="还没有共享话题。"/>}
 {threads.length>0&&<ul className="a3-list">{threads.map((t:any)=><li key={t.thread_id} className="a3-card"><button type="button" className="a3-card-main" onClick={()=>openThread(t.thread_id)}><span className="a3-card-title">{t.title||"共享话题"}</span><span className="a3-tag">{(t.participants||[]).join(" · ")||"无参与者"}</span><span className="a3-sub">当前负责：{t.active_bot||"—"} · {t.message_count??0} 条</span></button></li>)}</ul>}
 {loading&&<div className="wb-empty" role="status">正在加载话题…</div>}
 {thread&&<article className="a3-panel"><h2>{thread.title||"共享话题"}</h2>
  <p className="a3-sub">参与者：</p><div className="wb-page-actions">{participants.map((b:string)=><span key={b} className="a3-tag" title={b===thread.active_bot?"当前负责":"参与者"}><BotDot name={b} size={22}/> {b}{b===thread.active_bot?"（当前负责）":""}</span>)}</div>
  <div className="wb-chat-list">{(thread.messages||[]).length===0?<p className="a3-sub">这个话题还没有发言。</p>:(thread.messages||[]).map((m:any)=>(m.kind==="event"?<div key={m.seq} className="wb-notice" role="status">📌 {m.content}<span className="a3-sub">　{fmtTime(m.created_at)}</span></div>:<div key={m.seq} className="wb-msg wb-msg-bot"><span className="wb-msg-author" style={{fontSize:13}}><BotDot name={m.bot_name||"?"} size={14} bare/> {m.bot_name||"Bot"}</span><div className="wb-msg-body"><p className="wb-msg-text">{m.content}</p><span className="wb-msg-time">{fmtTime(m.created_at)}</span></div></div>))}</div>
  <h3>交接</h3><p className="a3-sub">把话题交给另一位参与的 Bot；交接会作为一条事件记进上面这段历史，并写进审计。</p>
  <div className="a3-row"><label>交给<select value={handoffTo} onChange={e=>setHandoffTo(e.target.value)}><option value="">选一位参与的 Bot…</option>{others.map((b:string)=><option key={b} value={b}>{b}</option>)}</select></label><button className="wb-primary-btn" disabled={busy==="handoff"||!handoffTo} onClick={handoff}>{busy==="handoff"?"交接中…":"交接话题"}</button></div>
  <h3>发言</h3><div className="a3-row"><label>以哪个 Bot 的身份发言<select value={speakBot} onChange={e=>setSpeakBot(e.target.value)}>{participants.map((b:string)=><option key={b} value={b}>{b}</option>)}</select></label></div>
  <label className="a3-field">发言内容<textarea value={text} onChange={e=>setText(e.target.value)} placeholder="写一句话，代表这个 Bot 在话题里发言" maxLength={8000}/></label>
  <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="send"} onClick={send}>{busy==="send"?"发送中…":"发送"}</button><button className="wb-quiet-btn" onClick={()=>thread&&refreshThread(thread.thread_id)}>刷新</button></div>
 </article>}
 </section>}
