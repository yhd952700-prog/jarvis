import React from "react";
import {api,useApi} from "../lib/api";
import {States,DataView} from "../lib/ui";
import {e6store,fmtDate} from "../lib/e6store";
/* E6 子批 2：586 任务日历 / 587 筛选 / 588 排序 / 589 详情 / 590 进度条 /
   591 取消 / 592 重试 / 593 优先级 / 594 截止 / 595 提醒 / 596 分配 /
   597 历史 / 598 统计 / 599 搜索 / 600 导出。
   后端台账 /v1/tasks（七态、batch 改状态/派活、retry、detail/runs/steps）；
   优先级/截止/提醒台账无此列，仅本机标注并明示。底部保留原审计区。 */
const STATUS:Record<string,string>={pending_assignment:"待分配",pending:"待执行",running:"执行中",
 reviewing:"待审核",completed:"已完成",failed:"失败",cancelled:"已取消"};
const PRIO:Record<string,number>={高:0,普通:1,低:2};
export default function TasksE6(){
 const[reloadKey,setReloadKey]=React.useState(0);
 const list=useApi(`/v1/tasks?limit=200&_r=${reloadKey}`);
 const audit=useApi("/v1/audit/summary");
 const[status,setStatus]=React.useState("");
 const[query,setQuery]=React.useState("");
 const[sort,setSort]=React.useState("created_desc");
 const[detail,setDetail]=React.useState<any>(null);
 const[msg,setMsg]=React.useState("");
 const[assignName,setAssignName]=React.useState("");
 const[metaTick,setMetaTick]=React.useState(0);
 const now=new Date();const[calY,setCalY]=React.useState(now.getFullYear());const[calM,setCalM]=React.useState(now.getMonth());
 const items:any[]=(list.data as any)?.items||[];
 const q=query.trim().toLowerCase();
 let shown=items.filter(t=>(!status||t.status===status)&&(!q||
  String(t.title||"").toLowerCase().includes(q)||String(t.description||"").toLowerCase().includes(q)||
  String(t.assignee_name||t.assignee?.name||"").toLowerCase().includes(q)));
 shown=[...shown].sort((a,b)=>{
  if(sort==="title")return String(a.title).localeCompare(String(b.title));
  if(sort==="status")return String(a.status).localeCompare(String(b.status));
  if(sort==="priority")return (PRIO[e6store.taskMeta(a.task_id).priority]??1)-(PRIO[e6store.taskMeta(b.task_id).priority]??1);
  if(sort==="due"){const da=e6store.taskMeta(a.task_id).due||"9999",db=e6store.taskMeta(b.task_id).due||"9999";return da.localeCompare(db)}
  const ea=a.created_at_epoch||0,eb=b.created_at_epoch||0;return sort==="created_asc"?ea-eb:eb-ea});
 const counts:Record<string,number>={};items.forEach(t=>{counts[t.status]=(counts[t.status]||0)+1});
 const refresh=()=>setReloadKey(k=>k+1);
 async function openDetail(id:string){
  try{const d:any=await api(`/v1/tasks/${id}`);setDetail(d)}catch(e:any){setMsg("任务详情读取未成功："+(e.message||""))}}
 async function cancel(id:string){
  try{const r:any=await api("/v1/tasks/batch",{method:"POST",body:JSON.stringify({task_ids:[id],action:"set_status",status:"cancelled"})});
   setMsg("任务已取消。"+JSON.stringify(r.results||r).slice(0,120));refresh()}catch(e:any){setMsg("取消未成功："+(e.message||""))}}
 async function retry(id:string){
  try{await api(`/v1/tasks/${id}/retry`,{method:"POST",body:"{}"});setMsg("已提交重试。");refresh()}
  catch(e:any){setMsg("重试未成功（只有失败步骤可重试）："+(e.message||""))}}
 async function assign(id:string){
  if(!assignName.trim()){setMsg("分配：请先填负责人名字。");return}
  try{await api("/v1/tasks/batch",{method:"POST",body:JSON.stringify({task_ids:[id],action:"assign",
   assignee_type:"human",assignee_id:assignName.trim(),assignee_name:assignName.trim()})});
   setMsg("已分配给「"+assignName.trim()+"」。");refresh()}catch(e:any){setMsg("分配未成功："+(e.message||""))}}
 async function remind(t:any){
  const meta=e6store.taskMeta(t.task_id);
  if(!meta.due){setMsg("提醒：先给任务设截止日期（594）。");return}
  const dueMs=new Date(meta.due+"T23:59:59").getTime();
  const within=dueMs-Date.now()<=meta.remindHours*3600*1000&&dueMs>=Date.now()-86400000;
  if(!within){setMsg(`提醒未触发：截止 ${meta.due} 不在提前 ${meta.remindHours} 小时窗口内。`);return}
  try{await api("/v1/a2a/notifications",{method:"POST",body:JSON.stringify({kind:"needs_decision",
   title:"任务临近截止："+(t.title||t.task_id),body:"截止日期 "+meta.due+"，请处理。"})});
   e6store.setTaskReminded(t.task_id,true);setMsg("已发控制台提醒通知（通知中心可见）。")}
  catch(e:any){setMsg("提醒未成功："+(e.message||""))}}
 function exportTasks(fmt:string){
  const rows=shown.map(t=>({task_id:t.task_id,title:t.title,status:STATUS[t.status]||t.status,
   assignee:t.assignee_name||"",created_at:t.created_at?fmtDate(t.created_at):"",
   priority:e6store.taskMeta(t.task_id).priority,due:e6store.taskMeta(t.task_id).due}));
  const body=fmt==="json"?JSON.stringify(rows,null,2):
   "task_id,title,status,assignee,created_at,priority,due\n"+rows.map(r=>
    [r.task_id,r.title,r.status,r.assignee,r.created_at,r.priority,r.due]
    .map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(",")).join("\n");
  const blob=new Blob([body],{type:fmt==="json"?"application/json":"text/csv;charset=utf-8"});
  const url=URL.createObjectURL(blob);const a=document.createElement("a");
  a.href=url;a.download="jarvis-tasks."+fmt;a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
  setMsg(`已导出 ${rows.length} 条任务（${fmt.toUpperCase()}）。`)}
 const firstDay=new Date(calY,calM,1);const daysInMonth=new Date(calY,calM+1,0).getDate();
 const calCells:(number|null)[]=[...Array(firstDay.getDay()).fill(null),
  ...Array.from({length:daysInMonth},(_,i)=>i+1)];
 const taskDay=(t:any)=>{const due=e6store.taskMeta(t.task_id).due;
  if(due){const[y,m,d]=due.split("-").map(Number);return y===calY&&m===calM+1?d:null}
  if(!t.created_at)return null;const d=new Date(t.created_at_epoch?t.created_at_epoch*1000:t.created_at);
  return d.getFullYear()===calY&&d.getMonth()===calM?d.getDate():null};
 const steps:any[]=detail?.steps||detail?.task?.steps||[];
 const doneSteps=steps.filter(s=>s.status==="completed").length;
 const progress=steps.length?Math.round(doneSteps/steps.length*100):
  (detail?.task?.status||detail?.status)==="completed"?100:0;
 const detailTask=detail?.task||detail;
 return <section className="wb-page wb-page-tasks" data-page="TasksAudit"><h1>活动日志</h1><p className="a3-sub">全部任务与审计记录都在这里：谁在什么时候做了什么。</p>
 <h2>任务统计（598）</h2>
 <p className="a3-sub" role="status">共 {items.length} 条任务{Object.keys(STATUS).map(s=>` · ${STATUS[s]} ${counts[s]||0}`).join("")}。</p>
 <div className="a3-row" aria-label="任务筛选与排序">
  <label>任务筛选（587）<select aria-label="任务状态筛选" value={status} onChange={e=>setStatus(e.target.value)}>
   <option value="">全部状态</option>{Object.entries(STATUS).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
  <label>任务排序（588）<select aria-label="任务排序" value={sort} onChange={e=>setSort(e.target.value)}>
   <option value="created_desc">创建时间新→旧</option><option value="created_asc">创建时间旧→新</option>
   <option value="title">标题</option><option value="status">状态</option>
   <option value="priority">优先级（仅本机）</option><option value="due">截止日期（仅本机）</option></select></label>
  <label>任务搜索（599）<input aria-label="搜索任务" value={query} onChange={e=>setQuery(e.target.value)} placeholder="标题、描述或负责人"/></label>
  <button type="button" className="wb-quiet-btn" onClick={refresh}>刷新</button>
  <button type="button" className="wb-quiet-btn" onClick={()=>exportTasks("csv")}>导出 CSV（600）</button>
  <button type="button" className="wb-quiet-btn" onClick={()=>exportTasks("json")}>导出 JSON（600）</button></div>
 <h2>任务日历（586）</h2>
 <div className="a3-row"><button type="button" className="wb-quiet-btn" aria-label="上个月"
   onClick={()=>{const d=new Date(calY,calM-1,1);setCalY(d.getFullYear());setCalM(d.getMonth())}}>上个月</button>
  <strong>{calY} 年 {calM+1} 月</strong>
  <button type="button" className="wb-quiet-btn" aria-label="下个月"
   onClick={()=>{const d=new Date(calY,calM+1,1);setCalY(d.getFullYear());setCalM(d.getMonth())}}>下个月</button>
  <span className="a3-sub">按截止日期（仅本机标注）或创建时间落格。</span></div>
 <div className="wb-task-calendar" aria-label="任务日历">
  {["日","一","二","三","四","五","六"].map(d=><div key={d} className="wb-cal-head">{d}</div>)}
  {calCells.map((d,i)=><div key={i} className="wb-cal-cell">{d&&<><span>{d}</span>
   {items.filter(t=>taskDay(t)===d).map(t=><button key={t.task_id} type="button" className="wb-cal-task"
    aria-label={"日历任务 "+(t.title||t.task_id)} onClick={()=>openDetail(t.task_id)}>{t.title||t.task_id}</button>)}</>}</div>)}
 </div>
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&shown.length===0}/>
 {msg&&<p role="status">{msg}</p>}
 {shown.length>0&&<table className="wb-table"><thead><tr><th>标题</th><th>状态</th><th>负责人</th>
  <th>创建时间</th><th>优先级（593）</th><th>截止（594）</th><th>操作</th></tr></thead><tbody>
  {shown.map(t=>{const meta=e6store.taskMeta(t.task_id);return <tr key={t.task_id}>
   <td>{t.title||t.task_id}</td><td>{STATUS[t.status]||t.status}</td><td>{t.assignee_name||t.assignee?.name||"—"}</td>
   <td>{fmtDate(t.created_at)}</td>
   <td><select aria-label={"优先级 "+(t.title||t.task_id)} value={meta.priority}
     onChange={e=>{e6store.setTaskMeta(t.task_id,{...meta,priority:e.target.value});setMetaTick(metaTick+1);setMsg("优先级已保存（仅本机，台账无此列）。")}}>
     <option>高</option><option>普通</option><option>低</option></select></td>
   <td><input type="date" aria-label={"截止日期 "+(t.title||t.task_id)} value={meta.due}
     onChange={e=>{e6store.setTaskMeta(t.task_id,{...meta,due:e.target.value});setMetaTick(metaTick+1);setMsg("截止日期已保存（仅本机，台账无此列）。")}}/></td>
   <td><button type="button" className="wb-quiet-btn" aria-label={"任务详情 "+(t.title||t.task_id)} onClick={()=>openDetail(t.task_id)}>详情（589）</button>
    <button type="button" className="wb-quiet-btn" aria-label={"取消任务 "+(t.title||t.task_id)} onClick={()=>cancel(t.task_id)}>取消（591）</button>
    <button type="button" className="wb-quiet-btn" aria-label={"重试任务 "+(t.title||t.task_id)} onClick={()=>retry(t.task_id)}>重试（592）</button>
    <button type="button" className="wb-quiet-btn" aria-label={"截止提醒 "+(t.title||t.task_id)} onClick={()=>remind(t)}>提醒（595）</button></td>
  </tr>})}</tbody></table>}
 {shown.length===0&&!list.loading&&!list.error&&<p className="a3-sub">这个筛选下没有任务。</p>}
 <div className="a3-row"><label>分配给（596）<input aria-label="分配负责人" value={assignName}
   onChange={e=>setAssignName(e.target.value)} placeholder="负责人名字"/></label>
  <span className="a3-sub">填好名字后，在任务详情里点「分配」。</span></div>
 {detail&&detailTask&&<div aria-label="任务详情（589）"><h2>任务详情（589）</h2>
  <p><strong>{detailTask.title||detailTask.task_id}</strong> · {STATUS[detailTask.status]||detailTask.status}
   · 负责人 {detailTask.assignee_name||detailTask.assignee?.name||"—"} · 创建 {fmtDate(detailTask.created_at)}</p>
  <p>{detailTask.description||""}</p>
  <div aria-label="任务进度条（590）"><span>进度 {progress}%（{doneSteps}/{steps.length} 步完成）</span>
   <div className="wb-progress"><div className="wb-progress-bar" style={{width:progress+"%"}}/></div></div>
  <div className="wb-page-actions">
   <button type="button" className="wb-primary-btn" onClick={()=>assign(detailTask.task_id)}>分配（596）</button>
   <button type="button" className="wb-quiet-btn" onClick={()=>setDetail(null)}>关闭详情</button></div>
  <h3>任务历史（597）</h3>
  {(detail.runs||[]).length===0?<p className="a3-sub">暂无执行记录。</p>:
   <ul>{(detail.runs||[]).map((r:any,i:number)=><li key={i}>{fmtDate(r.created_at||r.started_at)} · {r.status||r.kind||r.action||"记录"} {r.message||r.detail||""}</li>)}</ul>}
  {steps.length>0&&<><h3>子步骤</h3><ul>{steps.map((s:any,i:number)=>
   <li key={i}>{s.name||s.step_key} · {STATUS[s.status]||s.status}</li>)}</ul></>}
 </div>}
 <h2>审计</h2>
 {audit.loading?<p className="a3-sub">审计摘要读取中…</p>:audit.error?<div className="wb-notice" role="alert">{audit.error}</div>:<DataView data={audit.data}/>}
 </section>}
