import React, {useState} from "react";
import {api,useApi} from "../lib/api";
import {States} from "../lib/ui";
/* E4 子批 3：384 每日待办 / 385 截止提醒。
   后端：GET /v1/reminders、POST /v1/reminders（{text | title+run_at_local, repeat, lead_minutes}）、
   PATCH/DELETE /v1/reminders/{id}、GET /v1/reminders/pending。 */
export default function Reminders(){
 const list=useApi("/v1/reminders");
 const pending=useApi("/v1/reminders/pending");
 const[title,setTitle]=useState("");const[runAt,setRunAt]=useState("");const[repeat,setRepeat]=useState("");const[lead,setLead]=useState("30");
 const[msg,setMsg]=useState("");
 const[local,setLocal]=useState<any[]>([]);const[deleted,setDeleted]=useState<string[]>([]);
 const items=[...local,...((list.data as any)?.reminders||(Array.isArray(list.data)?list.data:[]))].filter((r:any)=>!deleted.includes(String(r.id)));
 const now=Date.now();
 const dueSoon=[...items].filter((r:any)=>{const t=r.run_at_local||r.run_at;if(!t)return false;const ms=new Date(t).getTime();return ms>now&&ms-now<=24*3600*1000}).sort((a:any,b:any)=>new Date(a.run_at_local||a.run_at).getTime()-new Date(b.run_at_local||b.run_at).getTime());
 async function create(){if(!title.trim()){setMsg("先写待办内容。");return}setMsg("");try{const d:any=await api("/v1/reminders",{method:"POST",body:JSON.stringify({title:title.trim(),run_at_local:runAt||undefined,repeat:repeat||undefined,lead_minutes:lead?Number(lead):undefined})});const r=d.reminder||{id:"local-"+Date.now(),title:title.trim(),run_at_local:runAt};setLocal(l=>[r,...l]);setTitle("");setRunAt("");setMsg("待办已创建。")}catch(e:any){setMsg(e.message||"创建待办未成功")}}
 async function remove(id:string){setMsg("");try{await api(`/v1/reminders/${id}`,{method:"DELETE"});setDeleted(d=>[...d,String(id)]);setLocal(l=>l.filter(x=>String(x.id)!==String(id)));setMsg("待办已删除。")}catch(e:any){setMsg(e.message||"删除待办未成功")}}
 return <section className="wb-page" data-page="Reminders"><h1>提醒与待办</h1><p className="a3-sub">每日待办与截止提醒：到点由后端提醒投递，提前量（lead_minutes）决定提前多久提醒。</p>
 <h2>每日待办（384）</h2>
 <div className="a3-row"><label>待办<input aria-label="待办内容" value={title} onChange={e=>setTitle(e.target.value)} placeholder="如 给客户回电话"/></label><label>时间<input type="datetime-local" aria-label="待办时间" value={runAt} onChange={e=>setRunAt(e.target.value)}/></label><label>重复<select aria-label="重复" value={repeat} onChange={e=>setRepeat(e.target.value)}><option value="">不重复</option><option value="daily">每天</option><option value="weekly">每周</option></select></label><label>提前提醒（分钟）<input aria-label="提前提醒分钟" value={lead} onChange={e=>setLead(e.target.value)} inputMode="numeric"/></label><button type="button" className="wb-primary-btn" onClick={create}>创建待办</button></div>
 {msg&&<p role="status">{msg}</p>}
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&items.length===0}/>
 {items.length>0&&<table className="wb-table"><thead><tr><th>内容</th><th>时间</th><th>重复</th><th>提前（分钟）</th><th>操作</th></tr></thead><tbody>{items.map((r:any)=><tr key={r.id}><td>{r.title||r.text||"—"}</td><td>{r.run_at_local||r.run_at||"—"}</td><td>{r.repeat||"—"}</td><td>{r.lead_minutes??"—"}</td><td><button type="button" className="wb-quiet-btn" onClick={()=>remove(String(r.id))}>删除</button></td></tr>)}</tbody></table>}
 {items.length===0&&!list.loading&&!list.error&&<p className="a3-sub">还没有待办，先建一条。</p>}
 <h2>截止提醒（385）</h2>
 <p className="a3-sub">24 小时内到期的待办，按时间先后排；提前量（lead_minutes）决定提前多久提醒你。</p>
 {dueSoon.length===0?<p className="a3-sub">24 小时内没有到期的待办。</p>:<table className="wb-table"><thead><tr><th>内容</th><th>截止</th><th>提前（分钟）</th><th>剩余</th></tr></thead><tbody>{dueSoon.map((r:any)=>{const ms=new Date(r.run_at_local||r.run_at).getTime()-now;const h=Math.floor(ms/3600000);const m=Math.round(ms%3600000/60000);return <tr key={r.id}><td>{r.title||r.text||"—"}</td><td>{r.run_at_local||r.run_at}</td><td>{r.lead_minutes??"—"}</td><td>{h>0?`${h} 小时 ${m} 分`:`${m} 分`}</td></tr>})}</tbody></table>}
 <h2>待投递</h2>
 <States loading={pending.loading} error={pending.error} empty={false}/>
 {(pending.data as any)?.pending?<p>下一条待投递：{JSON.stringify((pending.data as any).pending)}</p>:<p className="a3-sub">暂无待投递的提醒。</p>}
 </section>}
