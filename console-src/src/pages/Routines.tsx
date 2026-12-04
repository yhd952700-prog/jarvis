import React, {useState} from "react";
import {useApi,api} from "../lib/api";
import {States,EmptyState} from "../lib/ui";
/* §六补记三 ④（能力阶段已落地）：例行程序 = 自然语言指令 + 时间 + 执行窗口 + 手动/自动开关。
   后端 /v1/routines 全套 CRUD：POST ""（trigger_type schedule/webhook/
   email/calendar；action_kind chat_message/create_plan/web_research/
   agent_goal；schedule_text 自然语言时间优先于 schedule；window_start/
   window_end 执行窗口默认 08:00–22:00；auto_run 手动/自动默认自动）、
   GET ""、GET /summary、PATCH /{id}（改名/改时间/改窗口/改手动自动）、
   POST /{id}/enable|disable|run。触发作业走 LocalScheduler
   （jarvis.routine.fire），执行记录见 GET /v1/scheduler/jobs。 */
const TRIGGERS:[string,string][]=[["schedule","定时"],["webhook","Webhook"],["email","邮件"],["calendar","日历"]];
const ACTIONS:[string,string][]=[["chat_message","发消息"],["create_plan","做计划"],["web_research","网上调研"],["agent_goal","交给 Bot 做目标"]];
export default function Routines(){
 const list=useApi("/v1/routines");const sum=useApi("/v1/routines/summary");
 const[name,setName]=useState("");const[trigger,setTrigger]=useState("schedule");const[scheduleText,setScheduleText]=useState("");const[schedule,setSchedule]=useState("");const[timezone,setTimezone]=useState("Asia/Shanghai");const[actionKind,setActionKind]=useState("chat_message");const[actionText,setActionText]=useState("");const[agentBot,setAgentBot]=useState("");const[windowStart,setWindowStart]=useState("08:00");const[windowEnd,setWindowEnd]=useState("22:00");const[autoRun,setAutoRun]=useState(true);
 const[busy,setBusy]=useState("");const[msg,setMsg]=useState("");const[confirmDup,setConfirmDup]=useState(false);
 const[costLimit,setCostLimit]=useState("");const[costPeriod,setCostPeriod]=useState("day");
 async function create(){if(!name.trim()){setMsg("先给例行程序起个名字。");return}let cap:any=undefined;if(costLimit.trim()!==""){const v=Number(costLimit);if(!isFinite(v)||v<0){setMsg("费用上限要填一个大于等于 0 的数字。");return}cap=v}setBusy("create");setMsg("");try{const d:any=await api("/v1/routines",{method:"POST",body:JSON.stringify({name:name.trim(),trigger_type:trigger,schedule:schedule.trim(),schedule_text:scheduleText.trim(),timezone:timezone.trim()||"Asia/Shanghai",action_kind:actionKind,action_text:actionText.trim(),agent_bot:agentBot.trim(),window_start:windowStart.trim()||"08:00",window_end:windowEnd.trim()||"22:00",auto_run:autoRun,confirm_duplicate:confirmDup,cost_limit:cap,cost_period:costPeriod})});setMsg(`已创建：${d.routine?.name||name}。${d.schedule_description||""}`);setName("");setActionText("");setSchedule("");setScheduleText("");setAgentBot("");setCostLimit("");setConfirmDup(false);location.reload()}catch(e:any){const m=String(e.message||e);if(m.includes("409")){setMsg("已有同名例行程序。确认要再建一条同名的吗？点一次「确认再建一条」再提交。");setConfirmDup(true)}else setMsg(m)}finally{setBusy("")}}
 async function toggleEnabled(r:any){setBusy(r.routine_id);setMsg("");try{await api(`/v1/routines/${r.routine_id}/${r.enabled?"disable":"enable"}`,{method:"POST",body:JSON.stringify({})});setMsg(r.enabled?"已停用。":"已启用。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function toggleAuto(r:any){setBusy("auto"+r.routine_id);setMsg("");try{await api(`/v1/routines/${r.routine_id}`,{method:"PATCH",body:JSON.stringify({auto_run:!r.auto_run})});setMsg(r.auto_run?"已改为手动：到点只记待审批，等你点「手动跑一次」。":"已改为自动：到点自动跑。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function runNow(r:any){setBusy("run"+r.routine_id);setMsg("");try{await api(`/v1/routines/${r.routine_id}/run`,{method:"POST",body:JSON.stringify({})});setMsg(`已手动跑一次：${r.name}。`);location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 const s:any=sum.data;const routines:any[]=(list.data as any)?.routines||[];
 return <section className="wb-page" data-page="Routines"><h1>例行程序</h1><p className="a3-sub">用一句话告诉 Bot 要定期做什么、什么时候做；手动跑一次，或交给它自动跑。</p>
 <States loading={sum.loading} error={sum.error} empty={false}/>
 {s&&<p className="a3-sub">共 {s.total??0} 条 · 启用 {s.enabled??0} 条 · 24 小时内失败 {s.failed_24h??0} 次{s.paused_all?" · 全部已暂停":""}</p>}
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
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&routines.length===0}/>
 {routines.length===0&&!list.loading&&!list.error&&<EmptyState text="还没有例行程序。"/>}
 {routines.map((r:any)=><RoutineRow key={r.routine_id||r.id} r={r} busy={busy} onToggleEnabled={()=>toggleEnabled(r)} onToggleAuto={()=>toggleAuto(r)} onRun={()=>runNow(r)} setMsg={setMsg}/>)}
 {(list.data as any)?.paused_all&&<p className="a3-sub">全部例行程序当前处于暂停状态（settings pause-all）。</p>}</section>}
function RoutineRow({r,busy,onToggleEnabled,onToggleAuto,onRun,setMsg}:{r:any;busy:string;onToggleEnabled:()=>void;onToggleAuto:()=>void;onRun:()=>void;setMsg:(s:string)=>void}){
 const[newSchedule,setNewSchedule]=useState("");const[newWindowStart,setNewWindowStart]=useState("");const[newWindowEnd,setNewWindowEnd]=useState("");const[newCostLimit,setNewCostLimit]=useState("");const[newCostPeriod,setNewCostPeriod]=useState("day");const[editing,setEditing]=useState(false);
 async function saveSchedule(){try{const body:any={};if(newSchedule.trim())body.schedule_text=newSchedule.trim();if(newWindowStart.trim())body.window_start=newWindowStart.trim();if(newWindowEnd.trim())body.window_end=newWindowEnd.trim();if(newCostLimit.trim()!==""){const v=Number(newCostLimit);if(!isFinite(v)||v<0){setMsg("费用上限要填一个大于等于 0 的数字。");return}body.cost_limit=v}if(newCostPeriod)body.cost_period=newCostPeriod;if(!Object.keys(body).length){setMsg("先写新时间、新窗口或新上限。");return}await api(`/v1/routines/${r.routine_id}`,{method:"PATCH",body:JSON.stringify(body)});setMsg("已保存。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}}
 const modeTag=!r.enabled?"已停用":(r.auto_run===false?"手动":"自动");
 return <article className="a3-panel"><h2>{r.name}<span className="a3-tag">{modeTag}</span>{r.auto_paused?<span className="a3-tag">已自动暂停</span>:null}</h2>
 <p>{r.action_text||r.plan_title||"（没有写指令）"}</p>
 <p className="a3-sub">触发：{r.trigger_type||""}　时间：{r.schedule||"未设"}{r.timezone?`（${r.timezone}）`:""}　窗口：{r.window_start||"08:00"}–{r.window_end||"22:00"}　动作：{r.action_kind||""}{r.agent_bot?`　Bot：${r.agent_bot}`:""}{r.cost_limit!=null?`　费用上限：${r.cost_limit}/${r.cost_period||"day"}`:"　费用上限：未设"}{r.next_run?`　下次：${new Date(typeof r.next_run==="number"?r.next_run*1000:r.next_run).toLocaleString()}`:""}{r.last_run_at?`　上次：${new Date(typeof r.last_run_at==="number"?r.last_run_at*1000:r.last_run_at).toLocaleString()}`:""}</p>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy===r.routine_id} onClick={onToggleEnabled}>{r.enabled?"停用":"启用"}</button><button className="wb-quiet-btn" disabled={busy==="auto"+r.routine_id} onClick={onToggleAuto}>{r.auto_run===false?"改自动":"改手动"}</button><button className="wb-quiet-btn" disabled={busy==="run"+r.routine_id} onClick={onRun}>手动跑一次</button><button className="wb-quiet-btn" onClick={()=>{setEditing(o=>!o);setNewSchedule("");setNewWindowStart(r.window_start||"");setNewWindowEnd(r.window_end||"");setNewCostLimit(r.cost_limit!=null?String(r.cost_limit):"");setNewCostPeriod(r.cost_period||"day")}}>改时间/窗口/上限</button></div>
 {editing&&<div className="a3-row"><input aria-label="新时间" value={newSchedule} onChange={e=>setNewSchedule(e.target.value)} placeholder="自然语言或 cron，例如 每天早上 8 点"/><input aria-label="窗口开始" value={newWindowStart} onChange={e=>setNewWindowStart(e.target.value)} placeholder="窗口开始 08:00"/><input aria-label="窗口结束" value={newWindowEnd} onChange={e=>setNewWindowEnd(e.target.value)} placeholder="窗口结束 22:00"/><input aria-label="费用上限" value={newCostLimit} onChange={e=>setNewCostLimit(e.target.value)} placeholder="费用上限，例如 0.5" inputMode="decimal"/><select aria-label="结算周期" value={newCostPeriod} onChange={e=>setNewCostPeriod(e.target.value)}><option value="day">每天</option><option value="week">每周</option><option value="month">每月</option></select><button className="wb-primary-btn" onClick={saveSchedule}>保存</button></div>}
 </article>}
