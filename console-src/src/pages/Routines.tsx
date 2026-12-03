import React, {useState} from "react";
import {useApi,api} from "../lib/api";
import {States,EmptyState} from "../lib/ui";
/* §六补记三 ④：例行程序 = 自然语言指令 + 时间 + 执行窗口 + 手动/自动开关。
   后端 /v1/routines 全套 CRUD：POST ""（trigger_type schedule/webhook/
   email/calendar；action_kind chat_message/create_plan/web_research/
   agent_goal）、GET ""、GET /summary、PATCH /{id}（改名/改时间）、
   POST /{id}/enable|disable|run。注意：后端没有独立的「执行窗口」字段，
   本面把排程本身当作执行窗口的来源展示，不编造窗口值。 */
const TRIGGERS:[string,string][]=[["schedule","定时"],["webhook","Webhook"],["email","邮件"],["calendar","日历"]];
const ACTIONS:[string,string][]=[["chat_message","发消息"],["create_plan","做计划"],["web_research","网上调研"],["agent_goal","交给 Bot 做目标"]];
export default function Routines(){
 const list=useApi("/v1/routines");const sum=useApi("/v1/routines/summary");
 const[name,setName]=useState("");const[trigger,setTrigger]=useState("schedule");const[schedule,setSchedule]=useState("");const[timezone,setTimezone]=useState("Asia/Shanghai");const[actionKind,setActionKind]=useState("chat_message");const[actionText,setActionText]=useState("");const[agentBot,setAgentBot]=useState("");
 const[busy,setBusy]=useState("");const[msg,setMsg]=useState("");const[confirmDup,setConfirmDup]=useState(false);
 async function create(){if(!name.trim()){setMsg("先给例行程序起个名字。");return}setBusy("create");setMsg("");try{const d:any=await api("/v1/routines",{method:"POST",body:JSON.stringify({name:name.trim(),trigger_type:trigger,schedule:schedule.trim(),timezone:timezone.trim()||"Asia/Shanghai",action_kind:actionKind,action_text:actionText.trim(),agent_bot:agentBot.trim(),confirm_duplicate:confirmDup})});setMsg(`已创建：${d.routine?.name||name}。`);setName("");setActionText("");setSchedule("");setAgentBot("");setConfirmDup(false);location.reload()}catch(e:any){const m=String(e.message||e);if(m.includes("409")){setMsg("已有同名例行程序。确认要再建一条同名的吗？点一次「确认再建一条」再提交。");setConfirmDup(true)}else setMsg(m)}finally{setBusy("")}}
 async function toggle(r:any){setBusy(r.routine_id);setMsg("");try{await api(`/v1/routines/${r.routine_id}/${r.enabled?"disable":"enable"}`,{method:"POST",body:JSON.stringify({})});setMsg(r.enabled?"已改为手动（停用自动跑）。":"已改为自动。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function runNow(r:any){setBusy("run"+r.routine_id);setMsg("");try{await api(`/v1/routines/${r.routine_id}/run`,{method:"POST",body:JSON.stringify({})});setMsg(`已手动跑一次：${r.name}。`)}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 const s:any=sum.data;const routines:any[]=(list.data as any)?.routines||[];
 return <section className="wb-page" data-page="Routines"><h1>例行程序</h1><p className="a3-sub">用一句话告诉 Bot 要定期做什么、什么时候做；手动跑一次，或交给它自动跑。</p>
 <States loading={sum.loading} error={sum.error} empty={false}/>
 {s&&<p className="a3-sub">共 {s.total??0} 条 · 自动 {s.enabled??0} 条 · 24 小时内失败 {s.failed_24h??0} 次{s.paused_all?" · 全部已暂停":""}</p>}
 <h2>新建例行程序</h2>
 <label className="a3-field">名字<input value={name} onChange={e=>setName(e.target.value)} placeholder="例如：每天早上整理询盘" maxLength={200}/></label>
 <label className="a3-field">自然语言指令（要做什么）<textarea value={actionText} onChange={e=>setActionText(e.target.value)} placeholder="例如：每天早上 8 点把昨晚的询盘邮件整理成一张表发我" maxLength={2000}/></label>
 <div className="a3-row"><label>触发<select value={trigger} onChange={e=>setTrigger(e.target.value)}>{TRIGGERS.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
 <label>时间（cron 排程）<input value={schedule} onChange={e=>setSchedule(e.target.value)} placeholder="例如：0 8 * * *"/></label>
 <label>时区<input value={timezone} onChange={e=>setTimezone(e.target.value)} placeholder="Asia/Shanghai"/></label></div>
 <div className="a3-row"><label>动作<select value={actionKind} onChange={e=>setActionKind(e.target.value)}>{ACTIONS.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
 <label>交给哪个 Bot（可选）<input value={agentBot} onChange={e=>setAgentBot(e.target.value)} placeholder="Bot 名字或编号"/></label></div>
 <p className="a3-sub">执行窗口：本期以后端排程为准，未单独设窗口——到排程时间就跑；想改时间用下面每条的「改时间」。</p>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="create"} onClick={create}>{confirmDup?"确认再建一条":"创建例行程序"}</button><span role="status">{msg}</span></div>
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&routines.length===0}/>
 {routines.length===0&&!list.loading&&!list.error&&<EmptyState text="还没有例行程序。"/>}
 {routines.map((r:any)=><RoutineRow key={r.routine_id||r.id} r={r} busy={busy} onToggle={()=>toggle(r)} onRun={()=>runNow(r)} setMsg={setMsg}/>)}
 {(list.data as any)?.paused_all&&<p className="a3-sub">全部例行程序当前处于暂停状态（settings pause-all）。</p>}</section>}
function RoutineRow({r,busy,onToggle,onRun,setMsg}:{r:any;busy:string;onToggle:()=>void;onRun:()=>void;setMsg:(s:string)=>void}){
 const[newSchedule,setNewSchedule]=useState("");const[editing,setEditing]=useState(false);
 async function saveSchedule(){try{await api(`/v1/routines/${r.routine_id}`,{method:"PATCH",body:JSON.stringify({schedule:newSchedule.trim()})});setMsg("时间已改。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}}
 return <article className="a3-panel"><h2>{r.name}<span className="a3-tag">{r.enabled?"自动":"手动"}</span>{r.auto_paused?<span className="a3-tag">已自动暂停</span>:null}</h2>
 <p>{r.action_text||r.plan_title||"（没有写指令）"}</p>
 <p className="a3-sub">触发：{r.trigger_type||""}　时间：{r.schedule||"未设"}{r.timezone?`（${r.timezone}）`:""}　动作：{r.action_kind||""}{r.agent_bot?`　Bot：${r.agent_bot}`:""}{r.next_run?`　下次：${new Date(typeof r.next_run==="number"?r.next_run*1000:r.next_run).toLocaleString()}`:""}{r.last_run_at?`　上次：${new Date(typeof r.last_run_at==="number"?r.last_run_at*1000:r.last_run_at).toLocaleString()}`:""}</p>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy===r.routine_id} onClick={onToggle}>{r.enabled?"改手动":"改自动"}</button><button className="wb-quiet-btn" disabled={busy==="run"+r.routine_id} onClick={onRun}>手动跑一次</button><button className="wb-quiet-btn" onClick={()=>{setEditing(o=>!o);setNewSchedule(r.schedule||"")}}>改时间</button></div>
 {editing&&<div className="a3-row"><input aria-label="新排程" value={newSchedule} onChange={e=>setNewSchedule(e.target.value)} placeholder="cron 排程，例如 0 8 * * *"/><button className="wb-primary-btn" onClick={saveSchedule}>保存时间</button></div>}
 </article>}
