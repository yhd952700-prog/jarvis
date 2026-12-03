import React, {useState} from "react";
import {useApi,api} from "../lib/api";
import {States,EmptyState} from "../lib/ui";
/* §六补记三 ⑬：统一收件箱——每条消息标清来源。
   后端 GET /v1/inbox/messages?channel=&source=&limit=&offset=（每条 id /
   channel / source / kind / title / sender / snippet / created_at /
   read）、POST /v1/inbox/messages/{id}/read、GET /v1/inbox/summary。 */
export default function Inbox(){
 const[channel,setChannel]=useState("");const[source,setSource]=useState("");const[unreadOnly,setUnreadOnly]=useState(false);const[offset,setOffset]=useState(0);
 const LIMIT=50;
 const qs=new URLSearchParams({limit:String(LIMIT),offset:String(offset)});if(channel)qs.set("channel",channel);if(source)qs.set("source",source);
 const list=useApi(`/v1/inbox/messages?${qs.toString()}`);const sum=useApi("/v1/inbox/summary");
 const[busy,setBusy]=useState("");const[msg,setMsg]=useState("");
 const d:any=list.data;let messages:any[]=(d?.messages||[]);if(unreadOnly)messages=messages.filter((m:any)=>!m.read);
 const s:any=sum.data;
 async function markRead(m:any){setBusy(m.id);setMsg("");try{await api(`/v1/inbox/messages/${m.id}/read`,{method:"POST",body:JSON.stringify({})});setMsg("已标为已读。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 function fmtTime(v:any){if(!v)return "";const t=typeof v==="number"?(v>1e12?v:v*1000):Date.parse(v);return isNaN(t)?String(v):new Date(t).toLocaleString()}
 return <section className="wb-page" data-page="Inbox"><h1>收件箱</h1><p className="a3-sub">各渠道的消息收在一个地方，每条都标清是哪个渠道、哪类来源发来的。</p>
 <States loading={sum.loading} error={sum.error} empty={false}/>
 {s&&<p className="a3-sub">共 {s.total??0} 条 · 未读 {s.unread??0} 条{s.by_channel?`　按渠道：${Object.entries(s.by_channel).map(([k,v]:[string,any])=>`${k} ${v.total}（未读 ${v.unread}）`).join(" · ")}`:""}{s.by_source?`　按来源：${Object.entries(s.by_source).map(([k,v]:[string,any])=>`${k} ${v.total}（未读 ${v.unread}）`).join(" · ")}`:""}</p>}
 <div className="a3-row"><label>渠道<input value={channel} onChange={e=>{setChannel(e.target.value);setOffset(0)}} placeholder="例如 a2a"/></label>
 <label>来源<input value={source} onChange={e=>{setSource(e.target.value);setOffset(0)}} placeholder="例如 notification"/></label>
 <label><input type="checkbox" checked={unreadOnly} onChange={e=>setUnreadOnly(e.target.checked)}/> 只看未读</label>
 <button className="wb-quiet-btn" onClick={()=>location.reload()}>刷新</button></div>
 {msg&&<div className="wb-notice" role="status">{msg}</div>}
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&messages.length===0}/>
 {messages.length===0&&!list.loading&&!list.error&&<EmptyState text="收件箱是空的。"/>}
 {messages.map((m:any)=><article key={m.id} className="wb-result-card"><p><strong>{m.title||"（无标题）"}</strong> {!m.read&&<span className="wb-approval-status" data-status="pending">未读</span>}</p>
 <p>{m.snippet||""}</p>
 <p className="a3-sub">来源：{m.source||"—"} · 渠道：{m.channel||"—"} · 类型：{m.kind||"—"}{m.sender?` · 发件：${m.sender}`:""}{m.created_at?` · ${fmtTime(m.created_at)}`:""}</p>
 {!m.read&&<div className="wb-page-actions"><button className="wb-quiet-btn" disabled={busy===m.id} onClick={()=>markRead(m)}>标为已读</button></div>}
 </article>)}
 {d&&<div className="wb-page-actions"><button className="wb-quiet-btn" disabled={offset===0} onClick={()=>setOffset(o=>Math.max(0,o-LIMIT))}>上一页</button><span className="a3-sub">第 {Math.floor(offset/LIMIT)+1} 页，共 {d.total??0} 条</span><button className="wb-quiet-btn" disabled={offset+messages.length>=(d.total||0)} onClick={()=>setOffset(o=>o+LIMIT)}>下一页</button></div>}
 </section>}
