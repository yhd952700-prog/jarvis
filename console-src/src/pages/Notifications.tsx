import React, {useState} from "react";
import {api,useApi} from "../lib/api";
import {States} from "../lib/ui";
import {e4store} from "../lib/e4store";
/* E4 子批 3：383 通知分级 / 389 手机通知（控制台内记录 + 免打扰，不做手机真推送——推送通道属 W12）。
   后端通知只分三类（src/gateway/a2a.py NOTICE_KINDS）：done 已完成 / stuck 卡住了 / needs_decision 要拍板。 */
const KIND_LABEL:Record<string,string>={done:"已完成",stuck:"卡住了",needs_decision:"要拍板"};
export default function Notifications(){
 const[kind,setKind]=useState("");
 const[onlyUnacked,setOnlyUnacked]=useState(false);
 const list=useApi(`/v1/a2a/notifications?only_unacked=${onlyUnacked}`);
 const[ackMsg,setAckMsg]=useState("");
 const[ackedIds,setAckedIds]=useState<string[]>([]);
 const[dnd,setDnd]=useState(()=>e4store.dnd);
 const[levels,setLevels]=useState(()=>e4store.notifLevels);
 const items:any[]=(list.data as any)?.notifications||(Array.isArray(list.data)?list.data:[]);
 const shown=items.filter((n:any)=>!kind||n.kind===kind).filter((n:any)=>levels[n.kind]!==false);
 async function ack(id:string){setAckMsg("");try{await api(`/v1/a2a/notifications/${id}/ack`,{method:"POST",body:JSON.stringify({})});setAckedIds(a=>[...a,id]);setAckMsg("已确认一条通知。")}catch(e:any){setAckMsg(e.message||"确认未成功")}}
 return <section className="wb-page" data-page="Notifications"><h1>通知</h1><p className="a3-sub">通知只分三类：做完了 / 卡住了 / 要他拍板，不推过程流水。</p>
 <h2>通知分级（383）</h2>
 <div className="a3-row" role="group" aria-label="按级别筛选">{["", "done", "stuck", "needs_decision"].map(k=><button key={k||"all"} type="button" className={kind===k?"wb-primary-btn":"wb-quiet-btn"} onClick={()=>setKind(k)}>{k?KIND_LABEL[k]:"全部"}</button>)}<label><input type="checkbox" aria-label="只看未确认" checked={onlyUnacked} onChange={e=>setOnlyUnacked(e.target.checked)}/> 只看未确认</label><button type="button" className="wb-quiet-btn" onClick={()=>location.reload()}>刷新</button></div>
 <div className="a3-row" aria-label="级别开关">{Object.keys(KIND_LABEL).map(k=><label key={k}><input type="checkbox" aria-label={"显示"+KIND_LABEL[k]} checked={levels[k]!==false} onChange={e=>{const v={...levels,[k]:e.target.checked};setLevels(v);e4store.setNotifLevels(v)}}/> {KIND_LABEL[k]}</label>)}</div>
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&shown.length===0}/>
 {ackMsg&&<p role="status">{ackMsg}</p>}
 {shown.length>0&&<table className="wb-table"><thead><tr><th>级别</th><th>标题</th><th>内容</th><th>时间</th><th>状态</th><th>操作</th></tr></thead><tbody>{shown.map((n:any)=><tr key={n.id}><td>{KIND_LABEL[n.kind]||n.kind||"—"}</td><td>{n.title||"—"}</td><td>{n.body||""}</td><td>{n.created_at||""}</td><td>{n.acked||ackedIds.includes(n.id)?"已确认":"未确认"}</td><td>{!(n.acked||ackedIds.includes(n.id))&&<button type="button" className="wb-quiet-btn" onClick={()=>ack(n.id)}>确认</button>}</td></tr>)}</tbody></table>}
 {shown.length===0&&!list.loading&&!list.error&&<p className="a3-sub">这个级别下没有通知。</p>}
 <h2>手机通知（389）</h2>
 <p className="a3-sub">手机真推送属 W12，本页只做控制台内通知记录与免打扰：上面的列表就是本机通知记录；免打扰时段内不弹新通知提醒（记录照常记）。</p>
 <div className="a3-row"><label><input type="checkbox" aria-label="启用免打扰" checked={dnd.enabled} onChange={e=>{const v={...dnd,enabled:e.target.checked};setDnd(v);e4store.setDnd(v)}}/> 启用免打扰</label><label>开始<input type="time" aria-label="免打扰开始" value={dnd.start} onChange={e=>{const v={...dnd,start:e.target.value};setDnd(v);e4store.setDnd(v)}}/></label><label>结束<input type="time" aria-label="免打扰结束" value={dnd.end} onChange={e=>{const v={...dnd,end:e.target.value};setDnd(v);e4store.setDnd(v)}}/></label></div>
 {dnd.enabled&&<p className="a3-sub" role="status">免打扰已开（{dnd.start}–{dnd.end}），该时段不弹新通知提醒。</p>}
 </section>}
