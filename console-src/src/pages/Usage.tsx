import React, {useState} from "react";
import {api,useApi} from "../lib/api";
import {e4store} from "../lib/e4store";
import {States,EmptyState} from "../lib/ui";
/* §六补记三 ⑤：用量看得见——总量 / 按模型 / 按任务（还有按 Bot）。
   后端 GET /v1/usage/summary?days=N、GET /v1/usage/by-task?days=N。
   费用可能为 null：null 即「未知价」，必须明示，不得按 0 显示；
   未定价模型列在 unknown_models / unknown_price 里。 */
function costText(c:any,known?:any){if(c==null)return `未知价${known!=null?`（已知部分 $${known}）`:""}`;return `$${c}`}
export default function Usage(){
 const[days,setDays]=useState(30);
 const month30=useApi("/v1/usage/summary?days=30");
 const sum=useApi(`/v1/usage/summary?days=${days}`);const report=useApi(`/v1/usage/report?days=${days}`);const byTask=useApi(`/v1/usage/by-task?days=${days}&limit=50`);
 const s:any=sum.data;const tasks:any[]=(byTask.data as any)?.tasks||s?.by_task||[];
 return <section className="wb-page" data-page="Usage"><h1>用量与成本</h1><p className="a3-sub">模型调用与花销摆在明面上：哪个模型、哪个任务、哪个 Bot，用了多少、花了多少。</p>
 <div className="a3-row" role="group" aria-label="统计窗口">{[7,30,90].map(d=><button key={d} type="button" className={days===d?"wb-primary-btn":"wb-quiet-btn"} onClick={()=>setDays(d)}>近 {d} 天</button>)}<button type="button" className="wb-quiet-btn" onClick={()=>location.reload()}>刷新</button></div>
 <States loading={sum.loading} error={sum.error} empty={false}/>
 {s&&<><div className="a3-layer0"><div className="a3-num"><span className="a3-num-v">{s.calls??0}</span>调用次数</div><div className="a3-num"><span className="a3-num-v">{s.total_tokens??0}</span>Token 总量</div><div className="a3-num"><span className="a3-num-v">{costText(s.cost,s.cost_known_part)}</span>费用{s.cost_complete===false?"（部分未知价）":""}</div><div className="a3-num"><span className="a3-num-v">{s.tokens_in??0} / {s.tokens_out??0}</span>输入 / 输出 Token</div></div>
 {s.cost_message&&<p className="a3-sub">{s.cost_message}</p>}{s.budget_note&&<p className="a3-sub">{s.budget_note}</p>}
 {s.unknown_models?.length?<div className="wb-notice" role="note"><p>以下模型未定价，费用记为未知价，不计入总额：{s.unknown_models.join("、")}</p></div>:null}
 <h2>按模型</h2>{!s.by_model?.length?<p className="a3-sub">这个窗口里没有按模型的用量。</p>:<table className="wb-table"><thead><tr><th>模型</th><th>调用</th><th>Token</th><th>费用</th></tr></thead><tbody>{s.by_model.map((m:any,i:number)=><tr key={i}><td>{m.model||"未注明"}</td><td>{m.calls??0}</td><td>{(m.tokens_in||0)+(m.tokens_out||0)}</td><td>{costText(m.cost,m.cost_known_part)}{m.pricing_status==="unknown_price"?"（未知价）":""}</td></tr>)}</tbody></table>}
 <h2>按 Bot</h2>{!s.by_bot?.length?<p className="a3-sub">这个窗口里没有按 Bot 的用量。</p>:<table className="wb-table"><thead><tr><th>Bot</th><th>调用</th><th>Token</th><th>费用</th></tr></thead><tbody>{s.by_bot.map((b:any,i:number)=><tr key={i}><td>{b.bot_id||"未注明"}</td><td>{b.calls??0}</td><td>{b.total_tokens??0}</td><td>{costText(b.cost,b.cost_known_part)}{b.pricing_status==="unknown_price"?"（未知价）":""}</td></tr>)}</tbody></table>}
 </>}
 <h2>按任务</h2>
 <States loading={byTask.loading} error={byTask.error} empty={!byTask.loading&&!byTask.error&&tasks.length===0}/>
 {tasks.length===0&&!byTask.loading&&!byTask.error&&<EmptyState text="这个窗口里没有任务用量。"/>}
 {tasks.length>0&&<table className="wb-table"><thead><tr><th>任务</th><th>主模型</th><th>调用</th><th>Token</th><th>费用</th></tr></thead><tbody>{tasks.map((t:any)=><tr key={t.task_id}><td>{t.name||t.task_id}</td><td>{t.model||(t.models||[]).join("、")||"—"}</td><td>{t.calls??0}</td><td>{t.total_tokens??0}</td><td>{costText(t.cost,t.cost_known_part)}{t.pricing_status==="unknown_price"?"（未知价）":""}</td></tr>)}</tbody></table>}
 <ReportSection report={report.data} days={days}/>
 <BudgetCaps month={month30.data}/>
 </section>}

/* E4 子批 3：376 预算提醒 / 377 月度账单 / 378 省钱建议 / 379 成本上限锁死。 */
function BudgetCaps({month}:{month:any}){
 const alerts=useApi("/v1/ops/balance-alerts");
 const policy=useApi("/v1/a3s/usage/cap-policy");
 const bots=useApi("/v1/workbench/bots");
 const[capBot,setCapBot]=useState("");const[capUsd,setCapUsd]=useState("10");const[capMsg,setCapMsg]=useState("");
 const[thr,setThr]=useState(()=>String(e4store.budgetAlert().usd));const[thrOn,setThrOn]=useState(()=>e4store.budgetAlert().enabled);
 const[locked,setLocked]=useState(()=>e4store.costCapLocked());
 const[prov,setProv]=useState("");const[spendCap,setSpendCap]=useState("");const[alertMsg,setAlertMsg]=useState("");
 const monthCost=month?.cost;const over=thrOn&&monthCost!=null&&monthCost>=Number(thr||0);
 const tips:string[]=[];
 if(month){
  if(month.unknown_models?.length)tips.push("以下模型未定价，费用记为未知价："+month.unknown_models.join("、")+"。先给它们定价，否则上限拦不住。");
  const top=[...(month.by_model||[])].sort((a:any,b:any)=>(b.cost||0)-(a.cost||0))[0];
  if(top&&top.cost)tips.push("用量最大的模型是 "+(top.model||"未注明")+"，费用 $"+top.cost+"，占本月已知费用 "+(month.cost?Math.round(top.cost/month.cost*100)+"%":"—")+"。可考虑把它的任务换到更便宜的模型。");
  if(!month.calls)tips.push("本月暂无用量，先用起来再谈省钱。");
 }
 async function setCap(){if(!capBot||!capUsd)return;setCapMsg("");try{await api("/v1/a2a/usage/caps",{method:"POST",body:JSON.stringify({bot_id:capBot,cap_usd:Number(capUsd)})});setCapMsg("已给 Bot 设置月度上限 $"+capUsd+"。")}catch(e:any){setCapMsg(e.message||"设置上限未成功")}}
 async function saveAlert(){if(!prov||!spendCap)return;setAlertMsg("");try{await api("/v1/ops/balance-alerts/"+encodeURIComponent(prov),{method:"PUT",body:JSON.stringify({spend_cap:Number(spendCap)})});setAlertMsg("已设置 "+prov+" 的提醒上限 $"+spendCap+"。")}catch(e:any){setAlertMsg(e.message||"设置提醒未成功")}}
 const alertRows:any[]=Array.isArray(alerts.data)?alerts.data:(alerts.data&&typeof alerts.data==="object"?Object.entries(alerts.data).map(([k,v]:any)=>({provider:k,...(typeof v==="object"?v:{value:v})})):[]);
 return <>
 <h2>月度账单（377）</h2>
 {month?<div className="a3-layer0"><div className="a3-num"><span className="a3-num-v">{month.calls??0}</span>本月调用</div><div className="a3-num"><span className="a3-num-v">{month.total_tokens??0}</span>本月 Token</div><div className="a3-num"><span className="a3-num-v">{costText(month.cost,month.cost_known_part)}</span>本月费用{month.cost_complete===false?"（部分未知价）":""}</div></div>:<p className="a3-sub">本月账单读取中…</p>}
 <h2>预算提醒（376）</h2>
 <p className="a3-sub">后端余额提醒（GET /v1/ops/balance-alerts）+ 本机月度阈值提醒（仅本机）。</p>
 {alerts.loading?<p className="a3-sub">余额提醒读取中…</p>:alertRows.length===0?<p className="a3-sub">后端暂无余额提醒配置。</p>:<table className="wb-table"><thead><tr><th>渠道</th><th>提醒比例</th><th>上限</th></tr></thead><tbody>{alertRows.map((r:any,i:number)=><tr key={i}><td>{r.provider||r.name||"—"}</td><td>{r.alert_ratio??"—"}</td><td>{r.spend_cap??r.cap??"—"}</td></tr>)}</tbody></table>}
 <div className="a3-row"><label>提醒渠道<input aria-label="提醒渠道" value={prov} onChange={e=>setProv(e.target.value)} placeholder="如 openai / deepseek"/></label><label>上限（$）<input aria-label="提醒上限" value={spendCap} onChange={e=>setSpendCap(e.target.value)} inputMode="decimal"/></label><button type="button" className="wb-primary-btn" disabled={!prov||!spendCap} onClick={saveAlert}>设置提醒</button>{alertMsg&&<span role="status">{alertMsg}</span>}</div>
 <div className="a3-row"><label><input type="checkbox" aria-label="启用本机月度阈值" checked={thrOn} onChange={e=>{const v=e.target.checked;setThrOn(v);e4store.setBudgetAlert({enabled:v,usd:Number(thr||10)})}}/> 启用本机月度阈值提醒</label><label>阈值（$）<input aria-label="月度阈值" value={thr} onChange={e=>{setThr(e.target.value);e4store.setBudgetAlert({enabled:thrOn,usd:Number(e.target.value||10)})}} inputMode="decimal"/></label></div>
 {over&&<div className="wb-notice" role="alert"><p>本月费用已达 ${monthCost}，超过你设的阈值 ${thr}。请检查用量或调低上限。</p></div>}
 <h2>省钱建议（378）</h2><p className="a3-sub">按本月用量算的启发式建议（仅供参考，非后端定价）。</p>
 {tips.length===0?<p className="a3-sub">暂无建议。</p>:<ul>{tips.map((t,i)=><li key={i}>{t}</li>)}</ul>}
 <h2>成本上限锁死（379）</h2>
 <p className="a3-sub">给单个 Bot 设月度上限（POST /v1/a2a/usage/caps）；封顶规矩见下（GET /v1/a3s/usage/cap-policy）。</p>
 {policy.data&&<div className="wb-notice" role="note">{Object.entries(policy.data as any).map(([k,v]:any)=><p key={k}><b>{k}</b>：{String(v)}</p>)}</div>}
 <div className="a3-row"><label>Bot <select aria-label="上限 Bot" value={capBot} onChange={e=>setCapBot(e.target.value)}><option value="">选择 Bot</option>{(Array.isArray(bots.data)?bots.data:((bots.data as any)?.bots||[])).map((b:any)=><option key={b.id} value={b.id}>{b.name}</option>)}</select></label><label>上限（$）<input aria-label="成本上限" value={capUsd} onChange={e=>setCapUsd(e.target.value)} inputMode="decimal"/></label><button type="button" className="wb-primary-btn" disabled={!capBot||!capUsd} onClick={setCap}>设置上限</button>{capMsg&&<span role="status">{capMsg}</span>}</div>
 <div className="a3-row"><label><input type="checkbox" aria-label="成本上限锁死" checked={locked} onChange={e=>{const v=e.target.checked;setLocked(v);e4store.setCostCapLocked(v)}}/> 成本上限锁死（仅本机标记：锁死后本页不再提供改上限入口）</label></div>
 {locked&&<p className="a3-sub" role="status">已锁死：上限已定，改上限请先取消锁死。</p>}
 </>}


/* E6 537/541-550: curve/daily/forecast/compare/export/quota/recharge/billing/invoice/allocation/saving */
function ReportSection({report,days}:{report:any;days:number}){
 if(!report)return <><h2>用量曲线与报告</h2><p className="a3-sub">报告读取中…</p></>;
 const daily:any[]=report.daily||[];const maxTok=Math.max(1,...daily.map((d:any)=>d.total_tokens||0));
 function download(name:string,text:string,type:string){const blob=new Blob([text],{type});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
 function exportCsv(){const rows=[["date","calls","total_tokens","cost_known_part"],...daily.map((d:any)=>[d.date,d.calls,d.total_tokens,d.cost_known_part])];download("jarvis-usage-daily.csv",rows.map(r=>r.join(",")).join("\n"),"text/csv")}
 function exportJson(){download("jarvis-usage-report.json",JSON.stringify(report,null,2),"application/json")}
 return <>
 <h2>用量曲线（近 {days} 天）</h2>
 {daily.length===0?<p className="a3-sub">这个窗口里没有按日用量。</p>:<div>{daily.map((d:any)=><div key={d.date} className="a3-row"><span>{d.date}</span><span aria-hidden="true">{"█".repeat(Math.max(1,Math.round((d.total_tokens||0)/maxTok*20)))}</span><span className="a3-sub">{d.calls} 次 · {d.total_tokens} Token · 已知费用 ${d.cost_known_part}</span></div>)}</div>}
 <h2>用量日报</h2>
 {daily.length===0?<p className="a3-sub">暂无日报数据。</p>:<table className="wb-table"><thead><tr><th>日期</th><th>调用</th><th>Token</th><th>已知费用</th></tr></thead><tbody>{daily.map((d:any)=><tr key={d.date}><td>{d.date}</td><td>{d.calls}</td><td>{d.total_tokens}</td><td>${d.cost_known_part}{d.cost_complete===false?"（部分未知价）":""}</td></tr>)}</tbody></table>}
 <h2>用量预测</h2><p className="a3-sub">日均已知费用 ${report.forecast?.daily_avg_cost_known}，未来 30 天预计 ${report.forecast?.next_30d_cost_known}（{report.forecast?.basis}）。</p>
 <h2>用量对比（与上一窗口）</h2><p className="a3-sub">调用 {report.compare?.calls_delta>=0?"+":""}{report.compare?.calls_delta} · Token {report.compare?.tokens_delta>=0?"+":""}{report.compare?.tokens_delta} · 已知费用 {report.compare?.cost_known_delta>=0?"+":""}${report.compare?.cost_known_delta}</p>
 <h2>用量导出</h2><div className="wb-page-actions"><button type="button" className="wb-primary-btn" onClick={exportCsv}>导出日报 CSV</button><button type="button" className="wb-quiet-btn" onClick={exportJson}>导出报告 JSON</button></div>
 <h2>免费额度与充值入口</h2><p className="a3-sub">免费额度：{report.free_quota_note} 充值：{report.recharge_note}</p>
 <h2>账单历史与发票</h2>
 {(report.monthly_billing||[]).length===0?<p className="a3-sub">暂无按月账单。</p>:<table className="wb-table"><thead><tr><th>月份</th><th>调用</th><th>Token</th><th>已知费用</th></tr></thead><tbody>{report.monthly_billing.map((m:any)=><tr key={m.month}><td>{m.month}</td><td>{m.calls}</td><td>{m.total_tokens}</td><td>${m.cost_known_part}</td></tr>)}</tbody></table>}
 <p className="a3-sub">{report.invoice_note}</p>
 <h2>成本分摊</h2>
 <p className="a3-sub">按 Bot：{(report.allocation?.by_bot||[]).map((b:any)=>`${b.bot_id||"未注明"} ${b.share_pct==null?"—":b.share_pct+"%"}`).join(" · ")||"暂无"}</p>
 <p className="a3-sub">按模型：{(report.allocation?.by_model||[]).map((m:any)=>`${m.model||"未注明"} ${m.share_pct==null?"—":m.share_pct+"%"}`).join(" · ")||"暂无"}</p>
 <h2>省钱报告</h2>
 {(report.saving_tips||[]).length===0?<p className="a3-sub">暂无省钱建议。</p>:<ul>{report.saving_tips.map((t:string,i:number)=><li key={i}>{t}</li>)}</ul>}
 </>}
