import React, {useState} from "react";
import {useApi,api} from "../lib/api";
import {States,EmptyState} from "../lib/ui";
/* §六补记三 ⑪：验证与交付看得见——逐条打勾再交付。
   后端 GET /v1/verification/checklist?run_id=（7 条：run_completed /
   steps_all_completed / audit_trail_present / audit_chain_intact /
   approvals_resolved / teach_record / test_results；status passed /
   failed / pending；evidence 可能为 null）、POST /v1/verification/
   checklist/{item_id}/check {run_id, comment?}（失败条目打勾 409）。 */
const STATUS_LABEL:Record<string,string>={passed:"已通过",failed:"未通过",pending:"待核查"};
export default function Verification(){
 const[runId,setRunId]=useState("");const[submitted,setSubmitted]=useState("");
 const q=useApi(submitted?`/v1/verification/checklist?run_id=${encodeURIComponent(submitted)}`:"");
 const[comment,setComment]=useState("");const[busy,setBusy]=useState("");const[msg,setMsg]=useState("");
 const data:any=q.data;const items:any[]=data?.items||[];
 async function check(item:any){if(!submitted)return;setBusy(item.id);setMsg("");try{const d:any=await api(`/v1/verification/checklist/${item.id}/check`,{method:"POST",body:JSON.stringify({run_id:submitted,comment:comment.trim()})});setMsg(d.already_checked?"这一条已经通过了。":"已打勾。");location.reload()}catch(e:any){const m=String(e.message||e);setMsg(m.includes("409")?"这一条已有失败证据，不能人工打勾覆盖。":m)}finally{setBusy("")}}
 function submit(){if(!runId.trim()){setMsg("先填一个运行编号。");return}setMsg("");setSubmitted(runId.trim())}
 return <section className="wb-page" data-page="Verification"><h1>验证交付</h1><p className="a3-sub">交付前逐条核对证据：运行完成、步骤完成、审计留痕、审计链完整、审批已解决、教学记录、测试结果——七条全过再交付。</p>
 <div className="a3-row"><label>运行编号<input value={runId} onChange={e=>setRunId(e.target.value)} placeholder="例如 run id" onKeyDown={e=>{if(e.key==="Enter")submit()}}/></label><button className="wb-primary-btn" onClick={submit}>查看清单</button></div>
 <label className="a3-field">打勾备注（可选，写进审计）<input value={comment} onChange={e=>setComment(e.target.value)} placeholder="例如：已人工核对截图" maxLength={1000}/></label>
 {msg&&<div className="wb-notice" role="status">{msg}</div>}
 {!submitted&&<EmptyState text="填一个运行编号，查看它的交付清单。"/>}
 {submitted&&<States loading={q.loading} error={q.error} empty={false}/>}
 {data&&<><p className="a3-sub">运行：{data.run?.name||data.run_id}（{data.run?.status||""}）　通过 {data.summary?.passed??0} / 失败 {data.summary?.failed??0} / 待核查 {data.summary?.pending??0}，共 {data.summary?.total??items.length} 条</p>
 {items.map((it:any)=><article key={it.id} className="wb-result-card"><span className="wb-approval-status" data-status={it.status==="passed"?"approved":it.status==="failed"?"rejected":"pending"}>{STATUS_LABEL[it.status]||it.status}</span>
 <p><strong>{it.label||it.id}</strong></p>
 {it.evidence?<p className="a3-sub">证据：{it.evidence}</p>:<p className="a3-sub">暂无证据。</p>}
 {it.checked_at&&<p className="a3-sub">核查时间：{it.checked_at}{it.checked_by?` · 核查人：${it.checked_by}`:""}</p>}
 {it.source&&<p className="a3-sub">来源：{it.source}</p>}
 {it.status==="pending"&&<div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy===it.id} onClick={()=>check(it)}>打勾确认</button></div>}
 {it.status==="failed"&&<p className="a3-sub">已有失败证据，不能人工打勾覆盖——先修好失败项。</p>}
 </article>)}
 {data&&items.length===0&&<EmptyState text="这个运行没有清单条目。"/>}</>}
 </section>}
