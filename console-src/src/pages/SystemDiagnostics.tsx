import React, {useEffect,useState} from "react";
import {api,useApi} from "../lib/api";
import {States,DataView,Actions} from "../lib/ui";
const GET=['/v1/identity/summary', '/v1/identity/principals', '/v1/identity/permissions', '/v1/system/health']; const ACTS:[string,string,string][]=[['健康检查', 'GET', '/v1/health']];
export default function SystemDiagnostics(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-systemdiagnostics" data-page="SystemDiagnostics"><h1>系统状态</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<DeathReport/><Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
/* E8：最近死亡报告——读 GET /v1/status 的 last_death_report 字段（后端
   _collect_last_death_report：监管状态文件所指的最近一份有效报告，按
   died_at 取最新；无有效报告时 status=unknown + reason，不编造）。
   人读行只渲染该字段的真实值；原始 /v1/status 全文另以 DataView 附后。 */
function DeathReport(){const [tick,setTick]=useState(0);const [data,setData]=useState<any>(null);const [loading,setLoading]=useState(true);const [error,setError]=useState("");
 useEffect(()=>{let on=true;setLoading(true);api("/v1/status").then((d:any)=>{if(on){setData(d);setError("")}}).catch((e:any)=>{if(on)setError(String(e.message||e))}).finally(()=>{if(on)setLoading(false)});return()=>{on=false}},[tick]);
 const rep:any=data?.last_death_report;const diag:any=rep?.diagnosis||{};
 return <section className="wb-death-report" aria-label="最近死亡报告"><h2>最近死亡报告</h2>
 {loading?<div className="wb-empty" role="status">正在加载…</div>
 :error?<div className="wb-notice" role="alert">{error}</div>
 :rep?.status==="ok"?<><dl>
  <div><dt>进程</dt><dd>{String(rep.name??"—")}</dd></div>
  <div><dt>PID</dt><dd>{String(rep.pid??"—")}</dd></div>
  <div><dt>死亡时间</dt><dd>{String(rep.died_at??"—")}</dd></div>
  <div><dt>死因</dt><dd>{String(diag.cause??"—")}</dd></div>
  <div><dt>定位</dt><dd>{diag.located?"已定位":"未定位"}{diag.confidence?`（${String(diag.confidence)}）`:""}</dd></div>
  <div><dt>报告编号</dt><dd>{String(rep.report_id??"—")}</dd></div>
  <div><dt>报告路径</dt><dd>{String(rep.path??"—")}</dd></div>
 </dl><DataView data={data}/></>
 :<p>暂无死亡报告{rep?.reason?`：${String(rep.reason)}`:""}</p>}
 <button className="wb-quiet-btn" onClick={()=>setTick(t=>t+1)}>重新查询</button></section>}
