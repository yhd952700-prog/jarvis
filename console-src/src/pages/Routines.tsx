import React, {useState} from "react";
import {useApi,api} from "../lib/api";
import {States,EmptyState} from "../lib/ui";
import {e5store} from "../lib/e5store";
/* §六补记三 ④（能力阶段已落地）：例行程序 = 自然语言指令 + 时间 + 执行窗口 + 手动/自动开关。
   后端 /v1/routines 全套 CRUD：POST ""（trigger_type schedule/webhook/
   email/calendar；action_kind chat_message/create_plan/web_research/
   agent_goal；schedule_text 自然语言时间优先于 schedule；window_start/
   window_end 执行窗口默认 08:00–22:00；auto_run 手动/自动默认自动）、
   GET ""、GET /summary、PATCH /{id}（改名/改时间/改窗口/改手动自动）、
   POST /{id}/enable|disable|run。触发作业走 LocalScheduler
   （jarvis.routine.fire），执行记录见 GET /v1/scheduler/jobs。
   E5 子批 4：496 模板（e5store.saveRoutineTemplate / routineTemplates，存为模板 +
   从模板创建，仅本机）/ 497 分组（e5store.setRoutineGroup / routineGroup，
   每行分组指派 + 分组过滤，仅本机）/ 498 搜索（名字 / 指令本机过滤）/
   499 导出（列表导出 JSON 下载，本机）/ 500 失败重跑已有（runNow 走
   POST /v1/routines/{id}/run）。 */
const TRIGGERS:[string,string][]=[["schedule","定时"],["webhook","Webhook"],["email","邮件"],["calendar","日历"]];
const ACTIONS:[string,string][]=[["chat_message","发消息"],["create_plan","做计划"],["web_research","网上调研"],["agent_goal","交给 Bot 做目标"]];
export default function Routines(){
 const list=useApi("/v1/routines");const sum=useApi("/v1/routines/summary");
 const[name,setName]=useState("");const[trigger,setTrigger]=useState("schedule");const[scheduleText,setScheduleText]=useState("");const[schedule,setSchedule]=useState("");const[timezone,setTimezone]=useState("Asia/Shanghai");const[actionKind,setActionKind]=useState("chat_message");const[actionText,setActionText]=useState("");const[agentBot,setAgentBot]=useState("");const[windowStart,setWindowStart]=useState("08:00");const[windowEnd,setWindowEnd]=useState("22:00");const[autoRun,setAutoRun]=useState(true);
 const[busy,setBusy]=useState("");const[msg,setMsg]=useState("");const[confirmDup,setConfirmDup]=useState(false);
 const[costLimit,setCostLimit]=useState("");const[costPeriod,setCostPeriod]=useState("day");
 const[q,setQ]=useState("");const[grpFlt,setGrpFlt]=useState("全部");const[tplSel,setTplSel]=useState("");
 async function create(){if(!name.trim()){setMsg("先给例行程序起个名字。");return}let cap:any=undefined;if(costLimit.trim()!==""){const v=Number(costLimit);if(!isFinite(v)||v<0){setMsg("费用上限要填一个大于等于 0 的数字。");return}cap=v}setBusy("create");setMsg("");try{const d:any=await api("/v1/routines",{method:"POST",body:JSON.stringify({name:name.trim(),trigger_type:trigger,schedule:schedule.trim(),schedule_text:scheduleText.trim(),timezone:timezone.trim()||"Asia/Shanghai",action_kind:actionKind,action_text:actionText.trim(),agent_bot:agentBot.trim(),window_start:windowStart.trim()||"08:00",window_end:windowEnd.trim()||"22:00",auto_run:autoRun,confirm_duplicate:confirmDup,cost_limit:cap,cost_period:costPeriod})});setMsg(`已创建：${d.routine?.name||name}。${d.schedule_description||""}`);setName("");setActionText("");setSchedule("");setScheduleText("");setAgentBot("");setCostLimit("");setConfirmDup(false);location.reload()}catch(e:any){const m=String(e.message||e);if(m.includes("409")){setMsg("已有同名例行程序。确认要再建一条同名的吗？点一次「确认再建一条」再提交。");setConfirmDup(true)}else setMsg(m)}finally{setBusy("")}}
 async function toggleEnabled(r:any){setBusy(r.routine_id);setMsg("");try{await api(`/v1/routines/${r.routine_id}/${r.enabled?"disable":"enable"}`,{method:"POST",body:JSON.stringify({})});setMsg(r.enabled?"已停用。":"已启用。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function toggleAuto(r:any){setBusy("auto"+r.routine_id);setMsg("");try{await api(`/v1/routines/${r.routine_id}`,{method:"PATCH",body:JSON.stringify({auto_run:!r.auto_run})});setMsg(r.auto_run?"已改为手动：到点只记待审批，等你点「手动跑一次」。":"已改为自动：到点自动跑。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function pauseAll(paused:boolean){setBusy("pause-all");setMsg("");try{await api("/v1/routines/settings/pause-all",{method:"POST",body:JSON.stringify({paused})});setMsg(paused?"已全部暂停：到点不执行。":"已恢复全部。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function duplicate(r:any){setBusy("dup"+r.routine_id);setMsg("");try{const d:any=await api("/v1/routines",{method:"POST",body:JSON.stringify({name:(r.name||"例行程序")+"（副本）",trigger_type:r.trigger_type||"schedule",schedule:r.schedule||"",schedule_text:r.schedule_text||"",timezone:r.timezone||"Asia/Shanghai",action_kind:r.action_kind||"chat_message",action_text:r.action_text||"",agent_bot:r.agent_bot||"",window_start:r.window_start||"08:00",window_end:r.window_end||"22:00",auto_run:r.auto_run!==false,cost_limit:r.cost_limit??undefined,cost_period:r.cost_period||"day"})});setMsg(`已复制：${d.routine?.name||r.name}。`);location.reload()}catch(e:any){setMsg(e.message||"复制未成功，请稍后重试")}finally{setBusy("")}}
 async function runNow(r:any){setBusy("run"+r.routine_id);setMsg("");try{await api(`/v1/routines/${r.routine_id}/run`,{method:"POST",body:JSON.stringify({})});setMsg(`已手动跑一次：${r.name}。`);location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 const s:any=sum.data;const routines:any[]=(list.data as any)?.routines||[];
 /* E4 361：例行程序日历（next_run 落月格 + /v1/calendar/events） */
 const[calMonth,setCalMonth]=useState(()=>{const d=new Date();return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")});
 const calStart=calMonth+"-01";const calEnd=(()=>{const[y,m]=calMonth.split("-").map(Number);return new Date(y,m,0).toISOString().slice(0,10)})();
 const calEvents=useApi(`/v1/calendar/events?start=${calStart}T00:00:00&end=${calEnd}T23:59:59`);
 /* E4 365：失败提醒（24h 失败 + scheduler 失败任务） */
 const failedJobs=useApi("/v1/scheduler/jobs?status=failed&limit=20");
 const grpOpts=Array.from(new Set(routines.map((r:any)=>e5store.routineGroup(r.routine_id||r.id)).filter(Boolean)));
 const shown=routines.filter((r:any)=>{if(q.trim()&&!`${r.name||""} ${r.action_text||""}`.includes(q.trim()))return false;if(grpFlt!=="全部"&&e5store.routineGroup(r.routine_id||r.id)!==grpFlt)return false;return true});
 function applyTemplate(id:string){const t=e5store.routineTemplates().find((x:any)=>x.id===id);if(!t)return;setName(t.name);setSchedule(t.schedule||"");setScheduleText(t.schedule||"");setMsg(`已从模板填入：${t.name}。`)}
 function exportRoutines(){const blob=new Blob([JSON.stringify(shown,null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="jarvis-routines.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
 return <section className="wb-page" data-page="Routines"><h1>例行程序</h1><p className="a3-sub">用一句话告诉 Bot 要定期做什么、什么时候做；手动跑一次，或交给它自动跑。</p>
 <States loading={sum.loading} error={sum.error} empty={false}/>
 {s&&<p className="a3-sub">共 {s.total??0} 条 · 启用 {s.enabled??0} 条 · 24 小时内失败 {s.failed_24h??0} 次{s.paused_all?" · 全部已暂停":""}</p>}
 {(s?.failed_24h??0)>0&&<div className="wb-notice" role="alert">注意：24 小时内有 {s.failed_24h} 次例行程序失败。下为最近的失败任务（调度器），点开各条的“日志”看详情。</div>}
 <div className="wb-page-actions"><button className="wb-quiet-btn" disabled={busy==="pause-all"} onClick={()=>pauseAll(!(s?.paused_all))}>{s?.paused_all?"恢复全部例行程序":"全部暂停"}</button><span className="a3-sub">全部暂停后，到点不执行、不补跑。</span></div>
 {((failedJobs.data as any)?.jobs||[]).length>0&&<div><h3>最近失败的任务</h3>{((failedJobs.data as any)?.jobs||[]).slice(0,10).map((j:any)=><div key={j.job_id||j.id} className="a3-card"><span className="a3-card-title">{j.name||j.routine_name||j.job_id||"任务"}</span><span className="a3-sub">{j.status||"failed"}{j.error?` · ${j.error}`:""}{j.last_run_at||j.updated_at?` · ${new Date(typeof (j.last_run_at||j.updated_at)==="number"?(j.last_run_at||j.updated_at)*1000:(j.last_run_at||j.updated_at)).toLocaleString()}`:""}</span></div>)}</div>}
 <h2>日历</h2><p className="a3-sub">下次执行时间落在这张月历上；日历事件（/v1/calendar/events）同格显示。</p>
 <div className="wb-page-actions"><button className="wb-quiet-btn" onClick={()=>{const[y,m]=calMonth.split("-").map(Number);const d=new Date(y,m-2,1);setCalMonth(d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0"))}}>上个月</button><strong>{calMonth}</strong><button className="wb-quiet-btn" onClick={()=>{const[y,m]=calMonth.split("-").map(Number);const d=new Date(y,m,1);setCalMonth(d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0"))}}>下个月</button></div>
 <CalendarGrid month={calMonth} routines={routines} events={(calEvents.data as any)?.events||[]} loading={calEvents.loading}/>
 <h2>新建例行程序</h2>
 <label className="a3-field">名字<input value={name} onChange={e=>setName(e.target.value)} placeholder="例如：每天早上整理询盘" maxLength={200}/></label>
 <label className="a3-field">自然语言指令（要做什么）<textarea value={actionText} onChange={e=>setActionText(e.target.value)} placeholder="例如：每天早上 8 点把昨晚的询盘邮件整理成一张表发我" maxLength={2000}/></label>
 <div className="a3-row"><label>触发<select value={trigger} onChange={e=>setTrigger(e.target.value)}>{TRIGGERS.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
 <label>时间（自然语言，优先）<input value={scheduleText} onChange={e=>setScheduleText(e.target.value)} placeholder="例如：每天早上 8 点 / 每周一三五 9:30"/></label>
 <label>时间（cron，可不填）<input value={schedule} onChange={e=>setSchedule(e.target.value)} placeholder="例如：0 8 * * *"/></label>
 <label>时区<input value={timezone} onChange={e=>setTimezone(e.target.value)} placeholder="Asia/Shanghai"/></label></div>
 <div className="a3-row"><label>动作<select value={actionKind} onChange={e=>setActionKind(e.target.value)}>{ACTIONS.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
 <label>交给哪个 Bot（可选）<input value={agentBot} onChange={e=>setAgentBot(e.target.value)} placeholder="Bot 名字或编号"/></label>
 <label>执行窗口开始<input value={windowStart} onChange={e=>setWindowStart(e.target.value)} placeholder="08:00"/></label>
 <label>执行窗口结束<input value={windowEnd} onChange={e=>setWindowEnd(e.target.value)} placeholder="22:00"/></label>
 <label>到点自动跑<input type="checkbox" checked={autoRun} onChange={e=>setAutoRun(e.target.checked)}/></label></div>
 <div className="a3-row"><label>费用上限（可选，留空=不限）<input value={costLimit} onChange={e=>setCostLimit(e.target.value)} placeholder="例如：0.5" inputMode="decimal"/></label>
 <label>结算周期<select value={costPeriod} onChange={e=>setCostPeriod(e.target.value)}><option value="day">每天</option><option value="week">每周</option><option value="month">每月</option></select></label></div>
 <p className="a3-sub">费用上限：本期花费（运行记录 token × 默认模型价）达到上限时，到点跳过不执行、不补跑，跳过记在运行记录里；默认模型未定价时上限算不出来、本次不强制。</p>
 <p className="a3-sub">执行窗口：只在窗口内执行（默认 08:00–22:00，起止相同为全天，起始晚于结束为跨夜窗口）；窗口外到点记跳过、不补做。手动模式到点只记待审批，等你点「手动跑一次」。</p>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="create"} onClick={create}>{confirmDup?"确认再建一条":"创建例行程序"}</button><span role="status">{msg}</span></div>
 <div className="wb-page-actions" aria-label="例行程序搜索与分组"><label>搜索<input aria-label="搜索例行程序" value={q} onChange={e=>setQ(e.target.value)} placeholder="名字或指令里的词" maxLength={100}/></label><label>分组<select aria-label="例行程序分组筛选" value={grpFlt} onChange={e=>setGrpFlt(e.target.value)}><option value="全部">全部分组</option>{grpOpts.map((g:string)=><option key={g} value={g}>{g}</option>)}</select></label><label>从模板创建<select aria-label="例行程序模板" value={tplSel} onChange={e=>{setTplSel(e.target.value);if(e.target.value)applyTemplate(e.target.value)}}><option value="">选择模板…</option>{e5store.routineTemplates().map((t:any)=><option key={t.id} value={t.id}>{t.name}</option>)}</select></label><button className="wb-quiet-btn" onClick={exportRoutines}>导出 JSON</button><span className="a3-sub">搜索与分组只在本机过滤；模板只保存在本机。</span></div>
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&routines.length===0}/>
 {routines.length===0&&!list.loading&&!list.error&&<EmptyState text="还没有例行程序。"/>}
 {shown.length===0&&routines.length>0&&!list.loading&&!list.error&&<EmptyState text="没有符合筛选的例行程序。"/>}
 {shown.map((r:any)=><RoutineRow key={r.routine_id||r.id} r={r} busy={busy} onToggleEnabled={()=>toggleEnabled(r)} onToggleAuto={()=>toggleAuto(r)} onRun={()=>runNow(r)} onDuplicate={()=>duplicate(r)} setMsg={setMsg}/>)}
 {(list.data as any)?.paused_all&&<p className="a3-sub">全部例行程序当前处于暂停状态（settings pause-all）。</p>}</section>}
function RoutineRow({r,busy,onToggleEnabled,onToggleAuto,onRun,onDuplicate,setMsg}:{r:any;busy:string;onToggleEnabled:()=>void;onToggleAuto:()=>void;onRun:()=>void;onDuplicate:()=>void;setMsg:(s:string)=>void}){
 const[newSchedule,setNewSchedule]=useState("");const[newWindowStart,setNewWindowStart]=useState("");const[newWindowEnd,setNewWindowEnd]=useState("");const[newCostLimit,setNewCostLimit]=useState("");const[newCostPeriod,setNewCostPeriod]=useState("day");const[editing,setEditing]=useState(false);
 const[grp,setGrp]=useState(()=>e5store.routineGroup(r.routine_id||r.id));
 const[runs,setRuns]=useState<any[]|null>(null);const[runsBusy,setRunsBusy]=useState(false);const[showRuns,setShowRuns]=useState(false);
 async function loadRuns(){if(runs){setShowRuns(o=>!o);return}setRunsBusy(true);try{const d:any=await api(`/v1/routines/${r.routine_id}/runs`);setRuns((d as any)?.runs||[]);setShowRuns(true)}catch(e:any){setMsg(e.message||"日志未成功，请稍后重试")}finally{setRunsBusy(false)}}
 async function saveSchedule(){try{const body:any={};if(newSchedule.trim())body.schedule_text=newSchedule.trim();if(newWindowStart.trim())body.window_start=newWindowStart.trim();if(newWindowEnd.trim())body.window_end=newWindowEnd.trim();if(newCostLimit.trim()!==""){const v=Number(newCostLimit);if(!isFinite(v)||v<0){setMsg("费用上限要填一个大于等于 0 的数字。");return}body.cost_limit=v}if(newCostPeriod)body.cost_period=newCostPeriod;if(!Object.keys(body).length){setMsg("先写新时间、新窗口或新上限。");return}await api(`/v1/routines/${r.routine_id}`,{method:"PATCH",body:JSON.stringify(body)});setMsg("已保存。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}}
 const modeTag=!r.enabled?"已停用":(r.auto_run===false?"手动":"自动");
 return <article className="a3-panel"><h2>{r.name}<span className="a3-tag">{modeTag}</span>{e5store.routineGroup(r.routine_id||r.id)&&<span className="a3-tag">{e5store.routineGroup(r.routine_id||r.id)}</span>}{r.auto_paused?<span className="a3-tag">已自动暂停</span>:null}</h2>
 <p>{r.action_text||r.plan_title||"（没有写指令）"}</p>
 <p className="a3-sub">触发：{r.trigger_type||""}　时间：{r.schedule||"未设"}{r.timezone?`（${r.timezone}）`:""}　窗口：{r.window_start||"08:00"}–{r.window_end||"22:00"}　动作：{r.action_kind||""}{r.agent_bot?`　Bot：${r.agent_bot}`:""}{r.cost_limit!=null?`　费用上限：${r.cost_limit}/${r.cost_period||"day"}`:"　费用上限：未设"}{(r.next_run_at??r.next_run)?`　下次：${new Date(typeof (r.next_run_at??r.next_run)==="number"?(r.next_run_at??r.next_run)*1000:(r.next_run_at??r.next_run)).toLocaleString()}`:""}{r.last_run_at?`　上次：${new Date(typeof r.last_run_at==="number"?r.last_run_at*1000:r.last_run_at).toLocaleString()}`:""}</p>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy===r.routine_id} onClick={onToggleEnabled}>{r.enabled?"停用":"启用"}</button><button className="wb-quiet-btn" disabled={busy==="auto"+r.routine_id} onClick={onToggleAuto}>{r.auto_run===false?"改自动":"改手动"}</button><button className="wb-quiet-btn" disabled={busy==="run"+r.routine_id} onClick={onRun}>手动跑一次</button><button className="wb-quiet-btn" onClick={()=>{setEditing(o=>!o);setNewSchedule("");setNewWindowStart(r.window_start||"");setNewWindowEnd(r.window_end||"");setNewCostLimit(r.cost_limit!=null?String(r.cost_limit):"");setNewCostPeriod(r.cost_period||"day")}}>改时间/窗口/上限</button><button className="wb-quiet-btn" disabled={busy==="dup"+r.routine_id} onClick={onDuplicate}>复制</button><button className="wb-quiet-btn" disabled={runsBusy} onClick={loadRuns}>{runsBusy?"日志加载中…":showRuns?"收起日志":"日志"}</button><label>分组<input aria-label="例行程序分组" value={grp} onChange={e=>setGrp(e.target.value)} placeholder="例如：询盘" maxLength={40}/></label><button className="wb-quiet-btn" onClick={()=>{e5store.setRoutineGroup(r.routine_id||r.id,grp.trim());setMsg("分组已保存（仅本机）。")}}>保存分组</button><button className="wb-quiet-btn" onClick={()=>{e5store.saveRoutineTemplate({id:r.routine_id||r.id,name:r.name||"例行程序",schedule:r.schedule||r.schedule_text||""});setMsg("已存为模板（仅本机）。")}}>存为模板</button></div>
 {editing&&<div className="a3-row"><input aria-label="新时间" value={newSchedule} onChange={e=>setNewSchedule(e.target.value)} placeholder="自然语言或 cron，例如 每天早上 8 点"/><input aria-label="窗口开始" value={newWindowStart} onChange={e=>setNewWindowStart(e.target.value)} placeholder="窗口开始 08:00"/><input aria-label="窗口结束" value={newWindowEnd} onChange={e=>setNewWindowEnd(e.target.value)} placeholder="窗口结束 22:00"/><input aria-label="费用上限" value={newCostLimit} onChange={e=>setNewCostLimit(e.target.value)} placeholder="费用上限，例如 0.5" inputMode="decimal"/><select aria-label="结算周期" value={newCostPeriod} onChange={e=>setNewCostPeriod(e.target.value)}><option value="day">每天</option><option value="week">每周</option><option value="month">每月</option></select><button className="wb-primary-btn" onClick={saveSchedule}>保存</button></div>}
 {showRuns&&<div><h3>运行记录</h3>{!runs||runs.length===0?<p className="a3-sub">还没有运行记录。</p>:runs.map((u:any,i:number)=><div key={u.run_id||u.id||i} className="a3-card"><span className="a3-card-title">{u.status||"—"}</span><span className="a3-sub">{u.started_at?`开始 ${new Date(typeof u.started_at==="number"?u.started_at*1000:u.started_at).toLocaleString()}`:""}{u.finished_at?` · 结束 ${new Date(typeof u.finished_at==="number"?u.finished_at*1000:u.finished_at).toLocaleString()}`:""}{u.error?` · ${u.error}`:""}{u.skipped_reason?` · 跳过：${u.skipped_reason}`:""}</span></div>)}</div>}
 </article>}
function CalendarGrid({month,routines,events,loading}:{month:string;routines:any[];events:any[];loading:boolean}){
 const[y,m]=month.split("-").map(Number);const first=new Date(y,m-1,1);const days=new Date(y,m,0).getDate();const lead=(first.getDay()+6)%7;
 const byDay:Record<number,string[]>={};
 routines.forEach((r:any)=>{const nr=r.next_run_at??r.next_run;if(!nr)return;const d=new Date(typeof nr==="number"?nr*1000:nr);if(d.getFullYear()===y&&d.getMonth()+1===m){(byDay[d.getDate()] ||= []).push("⏰ "+(r.name||"例行程序"))}});
 events.forEach((e:any)=>{const raw=e.start||e.start_at||e.begin;if(!raw)return;const d=new Date(typeof raw==="number"?raw*1000:raw);if(isNaN(d.getTime()))return;if(d.getFullYear()===y&&d.getMonth()+1===m){(byDay[d.getDate()] ||= []).push("📅 "+(e.title||e.summary||"日历事件"))}});
 const cells:React.ReactNode[]=[];for(let i=0;i<lead;i++)cells.push(<div key={"b"+i} className="wb-cal-cell wb-cal-blank"/>);
 for(let d=1;d<=days;d++)cells.push(<div key={d} className="wb-cal-cell"><strong>{d}</strong>{(byDay[d]||[]).map((t,i)=><div key={i} className="wb-cal-item">{t}</div>)}</div>);
 return <div>{loading?<p className="a3-sub">日历加载中…</p>:null}<div className="wb-cal-grid" role="grid" aria-label={`${month} 例行程序日历`}><div className="wb-cal-cell wb-cal-head">一</div><div className="wb-cal-cell wb-cal-head">二</div><div className="wb-cal-cell wb-cal-head">三</div><div className="wb-cal-cell wb-cal-head">四</div><div className="wb-cal-cell wb-cal-head">五</div><div className="wb-cal-cell wb-cal-head">六</div><div className="wb-cal-cell wb-cal-head">日</div>{cells}</div></div>}
