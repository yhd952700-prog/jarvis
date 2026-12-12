import React, {useState} from "react";
import {api,useApi} from "../lib/api";
import {States} from "../lib/ui";
import {e4store} from "../lib/e4store";
import {e6store,fmtDate,beep} from "../lib/e6store";
/* E6 子批 1：566 通知列表 / 567 通知已读 / 568 通知删除 / 569 全部已读 /
   570 通知筛选 / 571 通知声音 / 572 通知免打扰 / 573 通知推送（只验控制台内
   记录与浏览器通知许可，不验手机真推送——推送通道属 W12）/ 574 通知邮件
   （无邮件通道，明示未接入）/ 575 通知记录（历史筛选 + 导出）。
   后端通知只分三类：done 已完成 / stuck 卡住了 / needs_decision 要拍板。 */
const KIND_LABEL:Record<string,string>={done:"已完成",stuck:"卡住了",needs_decision:"要拍板"};
export default function Notifications(){
 const[kind,setKind]=useState("");
 const[onlyUnacked,setOnlyUnacked]=useState(false);
 const[query,setQuery]=useState("");
 const[reloadKey,setReloadKey]=useState(0);
 const list=useApi(`/v1/a2a/notifications?only_unacked=${onlyUnacked}&_r=${reloadKey}`);
 const[msg,setMsg]=useState("");
 const[dnd,setDnd]=useState(()=>e4store.dnd);
 const[levels,setLevels]=useState(()=>e4store.notifLevels);
 const[sound,setSound]=useState(()=>e6store.notifSound);
 const[email,setEmail]=useState(()=>e6store.notifEmail);
 const[perm,setPerm]=useState(()=>typeof Notification!=="undefined"?Notification.permission:"unsupported");
 const items:any[]=(list.data as any)?.notifications||(Array.isArray(list.data)?list.data:[]);
 const q=query.trim().toLowerCase();
 const shown=items.filter((n:any)=>!kind||n.kind===kind)
  .filter((n:any)=>levels[n.kind]!==false)
  .filter((n:any)=>!q||String(n.title||"").toLowerCase().includes(q)||String(n.body||"").toLowerCase().includes(q));
 const refresh=()=>setReloadKey(k=>k+1);
 async function ack(id:string){try{await api(`/v1/a2a/notifications/${id}/ack`,{method:"POST",body:"{}"});setMsg("已确认一条通知。");refresh()}catch(e:any){setMsg(e.message||"确认未成功")}}
 async function ackAll(){try{const r:any=await api("/v1/a2a/notifications/ack-all",{method:"POST",body:"{}"});setMsg(`已全部标为已读（${r.acked_count??0} 条）。`);refresh()}catch(e:any){setMsg(e.message||"全部已读未成功")}}
 async function del(id:string){try{await api(`/v1/a2a/notifications/${id}`,{method:"DELETE"});setMsg("通知已删除。");refresh()}catch(e:any){setMsg(e.message||"删除未成功")}}
 function testSound(){if(sound)beep();setMsg(sound?"已播放测试提示音。":"通知声音未开启，先勾选「通知声音」。")}
 async function askPush(){
  if(typeof Notification==="undefined"){setMsg("此浏览器不支持通知许可。");return}
  try{const p=await Notification.requestPermission();setPerm(p);
   if(p==="granted"){new Notification("Jarvis 通知已开启",{body:"控制台内通知记录照常记；手机真推送属 W12，未接入。"});
    setMsg("浏览器通知许可已开启（控制台内记录 + 浏览器提醒；手机真推送未接入）。")}
   else setMsg("浏览器通知许可未开启（当前："+p+"），控制台内通知记录不受影响。");
  }catch{setMsg("请求通知许可未成功。")}}
 function exportRecord(){
  const blob=new Blob([JSON.stringify(items,null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob);const a=document.createElement("a");
  a.href=url;a.download="jarvis-notifications.json";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),5000);setMsg("通知记录已导出为 JSON。")}
 return <section className="wb-page" data-page="Notifications"><h1>通知</h1>
 <p className="a3-sub">通知只分三类：做完了 / 卡住了 / 要他拍板，不推过程流水。</p>
 <h2>通知列表（566）</h2>
 <div className="a3-row" role="group" aria-label="通知筛选（570）">{["", "done", "stuck", "needs_decision"].map(k=><button key={k||"all"} type="button" className={kind===k?"wb-primary-btn":"wb-quiet-btn"} onClick={()=>setKind(k)}>{k?KIND_LABEL[k]:"全部"}</button>)}
 <label><input type="checkbox" aria-label="只看未确认" checked={onlyUnacked} onChange={e=>setOnlyUnacked(e.target.checked)}/> 只看未确认</label>
 <label>搜索通知<input aria-label="搜索通知" value={query} onChange={e=>setQuery(e.target.value)} placeholder="标题或内容关键词"/></label>
 <button type="button" className="wb-quiet-btn" onClick={refresh}>刷新</button>
 <button type="button" className="wb-quiet-btn" onClick={ackAll}>全部已读（569）</button></div>
 <div className="a3-row" aria-label="级别开关">{Object.keys(KIND_LABEL).map(k=><label key={k}><input type="checkbox" aria-label={"显示"+KIND_LABEL[k]} checked={levels[k]!==false} onChange={e=>{const v={...levels,[k]:e.target.checked};setLevels(v);e4store.setNotifLevels(v)}}/> {KIND_LABEL[k]}</label>)}</div>
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&shown.length===0}/>
 {msg&&<p role="status">{msg}</p>}
 {shown.length>0&&<table className="wb-table"><thead><tr><th>级别</th><th>标题</th><th>内容</th><th>时间</th><th>状态</th><th>操作</th></tr></thead><tbody>{shown.map((n:any)=><tr key={n.id}><td>{KIND_LABEL[n.kind]||n.kind||"—"}</td><td>{n.title||"—"}</td><td>{n.body||""}</td><td>{fmtDate(n.created_at)}</td><td>{n.acked?"已读":"未读"}</td>
 <td>{!n.acked&&<button type="button" className="wb-quiet-btn" aria-label={"标为已读 "+(n.title||"")} onClick={()=>ack(n.id)}>已读（567）</button>}
 <button type="button" className="wb-quiet-btn" aria-label={"删除通知 "+(n.title||"")} onClick={()=>del(n.id)}>删除（568）</button></td></tr>)}</tbody></table>}
 {shown.length===0&&!list.loading&&!list.error&&<p className="a3-sub">这个筛选下没有通知。</p>}
 <h2>通知声音（571）</h2>
 <div className="a3-row"><label><input type="checkbox" aria-label="通知声音" checked={sound} onChange={e=>{setSound(e.target.checked);e6store.setNotifSound(e.target.checked);setMsg(e.target.checked?"通知声音已开（仅本机）。":"通知声音已关。")}}/> 通知声音（仅本机）</label>
 <button type="button" className="wb-quiet-btn" onClick={testSound}>试听提示音</button></div>
 <h2>通知免打扰（572）</h2>
 <p className="a3-sub">免打扰时段内不弹新通知提醒（记录照常记）。</p>
 <div className="a3-row"><label><input type="checkbox" aria-label="启用免打扰" checked={dnd.enabled} onChange={e=>{const v={...dnd,enabled:e.target.checked};setDnd(v);e4store.setDnd(v)}}/> 启用免打扰</label><label>开始<input type="time" aria-label="免打扰开始" value={dnd.start} onChange={e=>{const v={...dnd,start:e.target.value};setDnd(v);e4store.setDnd(v)}}/></label><label>结束<input type="time" aria-label="免打扰结束" value={dnd.end} onChange={e=>{const v={...dnd,end:e.target.value};setDnd(v);e4store.setDnd(v)}}/></label></div>
 {dnd.enabled&&<p className="a3-sub" role="status">免打扰已开（{dnd.start}–{dnd.end}），该时段不弹新通知提醒。</p>}
 <h2>通知推送（573）</h2>
 <p className="a3-sub">手机真推送属 W12，未接入；本页只验控制台内通知记录与浏览器通知许可。当前许可：{perm}。</p>
 <div className="wb-page-actions"><button type="button" className="wb-primary-btn" onClick={askPush}>开启浏览器通知</button></div>
 <h2>通知邮件（574）</h2>
 <p className="a3-sub">邮件通道未接入：后端无通知邮件端点。邮箱先保存在本机，接入后按此地址发送，绝不冒充已发送。</p>
 <div className="a3-row"><label>通知邮箱<input type="email" aria-label="通知邮箱" value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></label>
 <button type="button" className="wb-quiet-btn" onClick={()=>{e6store.setNotifEmail(email.trim());setMsg("通知邮箱已保存在本机（邮件未接入）。")}}>保存邮箱（仅本机）</button></div>
 <h2>通知记录（575）</h2>
 <p className="a3-sub">上方列表即本机通知记录（含已读/未读）；可导出 JSON 留档。共 {items.length} 条记录，当前筛选显示 {shown.length} 条。</p>
 <div className="wb-page-actions"><button type="button" className="wb-quiet-btn" disabled={items.length===0} onClick={exportRecord}>导出通知记录</button></div>
 </section>}
