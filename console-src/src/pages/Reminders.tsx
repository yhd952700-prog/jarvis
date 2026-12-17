import React, {useState} from "react";
import {api,useApi} from "../lib/api";
import {States} from "../lib/ui";
/* E4 子批 3：384 每日待办 / 385 截止提醒。
   后端：GET /v1/reminders、POST /v1/reminders（{text | title+run_at_local, repeat, lead_minutes}）、
   PATCH/DELETE /v1/reminders/{id}、GET /v1/reminders/pending。 */

/* P2(c) 提醒时间按账号时区换算：datetime-local 控件只给墙钟时间（本机时钟），
   后端把无偏移的 run_at_local 按账号时区理解（走查 F14）。换算分两头：
   - 发送：本机墙钟 -> 瞬时 -> 账号时区墙钟字符串再发，后端按账号时区读回同一瞬时；
   - 显示/剩余：后端回的 run_at_local 是账号时区墙钟，按账号时区解析成瞬时再算。
   账号时区未加载成功时退回旧行为（原样发送、本机解析），不回归。 */
function tzParts(zone: string, utcMs: number) {
  const dtf = new Intl.DateTimeFormat("en-US", { timeZone: zone, hour12: false, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const parts = dtf.formatToParts(new Date(utcMs));
  const get = (t: string) => parts.find((x) => x.type === t)?.value || "";
  return { y: Number(get("year")), mo: Number(get("month")), d: Number(get("day")), h: Number(get("hour")) % 24, mi: Number(get("minute")), se: Number(get("second")) };
}
function tzOffsetMs(zone: string, utcMs: number): number {
  const w = tzParts(zone, utcMs);
  return Date.UTC(w.y, w.mo - 1, w.d, w.h, w.mi, w.se) - utcMs;
}
function wallInZoneToUtcMs(wall: string, zone: string): number {
  const m = wall.match(/^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/);
  if (!m) return NaN;
  const naive = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]));
  let utc = naive - tzOffsetMs(zone, naive);
  utc = naive - tzOffsetMs(zone, utc);
  return utc;
}
function utcMsToWallInZone(utcMs: number, zone: string): string {
  const w = tzParts(zone, utcMs);
  const p2 = (n: number) => String(n).padStart(2, "0");
  return `${w.y}-${p2(w.mo)}-${p2(w.d)}T${p2(w.h)}:${p2(w.mi)}`;
}
function runAtMs(t: string | undefined, zone: string | null): number {
  if (!t) return NaN;
  if (zone) { const ms = wallInZoneToUtcMs(t, zone); if (!Number.isNaN(ms)) return ms; }
  return new Date(t).getTime();
}
export default function Reminders(){
 const list=useApi("/v1/reminders");
 const pending=useApi("/v1/reminders/pending");
 const settings=useApi("/v1/a2a/settings");
 const acctTz=typeof (settings.data as any)?.timezone==="string"&&(settings.data as any).timezone||null;
 const[title,setTitle]=useState("");const[runAt,setRunAt]=useState("");const[repeat,setRepeat]=useState("");const[lead,setLead]=useState("30");
 const[msg,setMsg]=useState("");
 const[local,setLocal]=useState<any[]>([]);const[deleted,setDeleted]=useState<string[]>([]);
 const items=[...local,...((list.data as any)?.reminders||(Array.isArray(list.data)?list.data:[]))].filter((r:any)=>!deleted.includes(String(r.id)));
 const now=Date.now();
 const dueSoon=[...items].filter((r:any)=>{const t=r.run_at_local||r.run_at;if(!t)return false;const ms=runAtMs(t,acctTz);return ms>now&&ms-now<=24*3600*1000}).sort((a:any,b:any)=>runAtMs(a.run_at_local||a.run_at,acctTz)-runAtMs(b.run_at_local||b.run_at,acctTz));
 async function create(){if(!title.trim()){setMsg("先写待办内容。");return}setMsg("");try{const d:any=await api("/v1/reminders",{method:"POST",body:JSON.stringify({title:title.trim(),run_at_local:runAt?(acctTz?utcMsToWallInZone(new Date(runAt).getTime(),acctTz):runAt):undefined,repeat:repeat||undefined,lead_minutes:lead?Number(lead):undefined})});const r=d.reminder||{id:"local-"+Date.now(),title:title.trim(),run_at_local:runAt?(acctTz?utcMsToWallInZone(new Date(runAt).getTime(),acctTz):runAt):runAt};setLocal(l=>[r,...l]);setTitle("");setRunAt("");setMsg("待办已创建。")}catch(e:any){setMsg(e.message||"创建待办未成功")}}
 async function remove(id:string){setMsg("");try{await api(`/v1/reminders/${id}`,{method:"DELETE"});setDeleted(d=>[...d,String(id)]);setLocal(l=>l.filter(x=>String(x.id)!==String(id)));setMsg("待办已删除。")}catch(e:any){setMsg(e.message||"删除待办未成功")}}
 return <section className="wb-page" data-page="Reminders"><h1>提醒与待办</h1><p className="a3-sub">每日待办与截止提醒：到点由后端提醒投递，提前量（lead_minutes）决定提前多久提醒。</p>
 <h2>每日待办（384）</h2>
 <div className="a3-row"><label>待办<input aria-label="待办内容" value={title} onChange={e=>setTitle(e.target.value)} placeholder="如 给客户回电话"/></label><label>时间（账号时区）<input type="datetime-local" aria-label="待办时间" value={runAt} onChange={e=>setRunAt(e.target.value)}/></label><label>重复<select aria-label="重复" value={repeat} onChange={e=>setRepeat(e.target.value)}><option value="">不重复</option><option value="daily">每天</option><option value="weekly">每周</option></select></label><label>提前提醒（分钟）<input aria-label="提前提醒分钟" value={lead} onChange={e=>setLead(e.target.value)} inputMode="numeric"/></label><button type="button" className="wb-primary-btn" onClick={create}>创建待办</button></div>
 <p className="a3-sub">填你本机时钟的时间，保存时换算成账号时区{acctTz?`（${acctTz}）`: ""}再发送；列表里的时间都是账号时区时间。</p>
 {msg&&<p role="status">{msg}</p>}
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&items.length===0}/>
 {items.length>0&&<table className="wb-table"><thead><tr><th>内容</th><th>时间（账号时区）</th><th>重复</th><th>提前（分钟）</th><th>操作</th></tr></thead><tbody>{items.map((r:any)=><tr key={r.id}><td>{r.title||r.text||"—"}</td><td>{r.run_at_local||r.run_at||"—"}</td><td>{r.repeat||"—"}</td><td>{r.lead_minutes??"—"}</td><td><button type="button" className="wb-quiet-btn" onClick={()=>remove(String(r.id))}>删除</button></td></tr>)}</tbody></table>}
 {items.length===0&&!list.loading&&!list.error&&<p className="a3-sub">还没有待办，先建一条。</p>}
 <h2>截止提醒（385）</h2>
 <p className="a3-sub">24 小时内到期的待办，按时间先后排；提前量（lead_minutes）决定提前多久提醒你。</p>
 {dueSoon.length===0?<p className="a3-sub">24 小时内没有到期的待办。</p>:<table className="wb-table"><thead><tr><th>内容</th><th>截止</th><th>提前（分钟）</th><th>剩余</th></tr></thead><tbody>{dueSoon.map((r:any)=>{const ms=runAtMs(r.run_at_local||r.run_at,acctTz)-now;const h=Math.floor(ms/3600000);const m=Math.round(ms%3600000/60000);return <tr key={r.id}><td>{r.title||r.text||"—"}</td><td>{r.run_at_local||r.run_at}</td><td>{r.lead_minutes??"—"}</td><td>{h>0?`${h} 小时 ${m} 分`:`${m} 分`}</td></tr>})}</tbody></table>}
 <h2>待投递</h2>
 <States loading={pending.loading} error={pending.error} empty={false}/>
 {(pending.data as any)?.pending?<p>下一条待投递：{JSON.stringify((pending.data as any).pending)}</p>:<p className="a3-sub">暂无待投递的提醒。</p>}
 </section>}
