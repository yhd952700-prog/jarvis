import React, {useState} from "react";
import {useApi,api} from "../lib/api";
import {States,EmptyState} from "../lib/ui";
/* §六补记三 ③：集中审批中心——汇总 + 按 run_id/kind 分组堆叠 + 三档
   （Allow once / Allow always / Deny）+ 常驻规则列表与撤销 + apply-rules。
   后端 GET /v1/approvals-center（groups）/summary/rules，POST …/allow-once
   |allow-always|deny、/apply-rules，DELETE /rules/{rule_id}。 */
function fmtRemain(s:any){if(s==null)return "无到期时间";if(s<=0)return "已过期";const m=Math.floor(s/60);return m>0?`剩余约 ${m} 分钟`:`剩余 ${s} 秒`}
export default function Approvals(){
 const sum=useApi("/v1/approvals-center/summary");const list=useApi("/v1/approvals-center?status=pending&limit=100");const rules=useApi("/v1/approvals-center/rules");
 const[busy,setBusy]=useState("");const[msg,setMsg]=useState("");const[done,setDone]=useState<Record<string,string>>({});
 async function decide(a:any,action:"allow-once"|"allow-always"|"deny"){const id=a.approval_id||a.id;setBusy(id+action);setMsg("");try{await api(`/v1/approvals-center/${id}/${action}`,{method:"POST",body:JSON.stringify({})});setDone(o=>({...o,[id]:action==="deny"?"已拒绝":action==="allow-always"?"已批准（以后都允许，已立常驻规则）":"已批准（仅这一次）"}));setMsg(action==="deny"?"已拒绝。":action==="allow-always"?"已批准，并立了常驻规则。":"已批准（仅这一次）。")}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function applyRules(){setBusy("apply");setMsg("");try{const d:any=await api("/v1/approvals-center/apply-rules",{method:"POST",body:JSON.stringify({})});setMsg(`已按常驻规则处理：批准 ${(d.approved_ids||[]).length} 项，匹配 ${d.matched||0} 项，跳过 ${(d.skipped||[]).length} 项。`);location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function revokeRule(ruleId:string){setBusy("rule"+ruleId);setMsg("");try{await api(`/v1/approvals-center/rules/${ruleId}`,{method:"DELETE"});setMsg("规则已撤销。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 const s:any=sum.data;const groups:any[]=(list.data as any)?.groups||[];
 return <section className="wb-page" data-page="Approvals"><h1>审批中心</h1><p className="a3-sub">所有等你拍板的请求都在这里，按运行与类型叠成一组一组，不用在对话里一条条翻。</p>
 <States loading={sum.loading} error={sum.error} empty={false}/>
 {s&&<div className="a3-layer0"><div className="a3-num"><span className="a3-num-v">{s.pending??0}</span>待批</div><div className="a3-num"><span className="a3-num-v">{s.overdue??0}</span>已过期</div><div className="a3-num"><span className="a3-num-v">{s.due_within_5m??0}</span>5 分钟内到期</div><div className="a3-num"><span className="a3-num-v">{s.matched_pending??0}</span>命中常驻规则</div><div className="a3-num"><span className="a3-num-v">{s.rules??0}</span>常驻规则</div><div className="a3-num"><span className="a3-num-v">{s.gate_pending??0}</span>闸门待批</div></div>}
 {s?.by_status&&<p className="a3-sub">按状态：{Object.entries(s.by_status).map(([k,v])=>`${k} ${v}`).join(" · ")}{s.by_kind?`　按类型：${Object.entries(s.by_kind).map(([k,v])=>`${k} ${v}`).join(" · ")}`:""}{s.by_reversibility?`　按可撤性：${Object.entries(s.by_reversibility).map(([k,v])=>`${k} ${v}`).join(" · ")}`:""}</p>}
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="apply"} onClick={applyRules}>按常驻规则处理待批</button><button className="wb-quiet-btn" onClick={()=>location.reload()}>刷新</button><span role="status">{msg}</span></div>
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&groups.length===0}/>
 {groups.length===0&&!list.loading&&!list.error&&<EmptyState text="没有待批的请求。"/>}
 {groups.map((g:any,i:number)=><article key={i} className="a3-panel"><h2>{g.kind||"未分类"}{g.run_id?` · 运行 ${g.run_id}`:""}<span className="a3-tag">{g.count} 项</span></h2><p className="a3-sub">来源：{g.source||"workflow"}</p>
  {(g.approvals||[]).map((a:any)=><div key={a.approval_id||a.id} className="wb-result-card"><span className="wb-approval-status" data-status={a.status||"pending"}>{a.status==="approved"?"已批准":a.status==="rejected"?"已拒绝":a.status==="expired"?"已过期":a.status==="superseded"?"已作废":"待批"}</span>
  <p><strong>{a.title||"需要你确认"}</strong></p><p>{a.action_text||a.description||a.risk_note||""}</p>
  <p className="a3-sub">可撤性：{a.reversibility?.label||"不可撤销"}。{a.reversibility?.remedy||""}　{fmtRemain(a.remaining_seconds)}{a.run?.name?`　运行：${a.run.name}（${a.run.status||""}）`:""}{a.matched_rule?`　命中常驻规则：${a.matched_rule.kind||""}`:""}</p>
  {done[a.approval_id||a.id]?<p role="status">{done[a.approval_id||a.id]}</p>:<div className="wb-page-actions"><button className="wb-primary-btn" disabled={!!busy||a.can_decide===false} onClick={()=>decide(a,"allow-once")}>仅这一次</button><button className="wb-primary-btn" disabled={!!busy||a.can_decide===false} onClick={()=>decide(a,"allow-always")}>以后都允许</button><button className="wb-quiet-btn" disabled={!!busy||a.can_decide===false} onClick={()=>decide(a,"deny")}>拒绝</button></div>}
  {a.can_decide===false&&<p className="a3-sub">这张卡不在你账上，不能由你决定。</p>}</div>)}
 </article>)}
 <h2>常驻规则</h2><p className="a3-sub">「以后都允许」立下的规则：同类请求以后自动放行。撤销后不再自动放行。</p>
 <States loading={rules.loading} error={rules.error} empty={false}/>
 {((rules.data as any)?.rules||[]).length===0&&!rules.loading&&!rules.error?<p className="a3-sub">还没有常驻规则。</p>:((rules.data as any)?.rules||[]).map((r:any)=><div key={r.rule_id} className="a3-card"><span className="a3-card-title">{r.title||r.kind||r.rule_id}</span><span className="a3-tag">{r.kind||""}</span><span className="a3-sub">{r.action_text||""}{r.targets?.length?` · 目标：${r.targets.join("、")}`:""}{r.created_by?` · 由 ${r.created_by} 创建`:""}</span><button className="wb-quiet-btn" disabled={busy==="rule"+r.rule_id} onClick={()=>revokeRule(r.rule_id)}>撤销</button></div>)}
 </section>}
