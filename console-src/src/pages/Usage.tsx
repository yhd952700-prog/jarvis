import React, {useState} from "react";
import {useApi} from "../lib/api";
import {States,EmptyState} from "../lib/ui";
/* §六补记三 ⑤：用量看得见——总量 / 按模型 / 按任务（还有按 Bot）。
   后端 GET /v1/usage/summary?days=N、GET /v1/usage/by-task?days=N。
   费用可能为 null：null 即「未知价」，必须明示，不得按 0 显示；
   未定价模型列在 unknown_models / unknown_price 里。 */
function costText(c:any,known?:any){if(c==null)return `未知价${known!=null?`（已知部分 $${known}）`:""}`;return `$${c}`}
export default function Usage(){
 const[days,setDays]=useState(30);
 const sum=useApi(`/v1/usage/summary?days=${days}`);const byTask=useApi(`/v1/usage/by-task?days=${days}&limit=50`);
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
 </section>}
