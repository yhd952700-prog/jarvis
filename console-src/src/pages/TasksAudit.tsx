import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions} from "../lib/ui";
const GET=['/v1/audit/events', '/v1/audit/summary', '/v1/events']; const ACTS:[string,string,string][]=[['导出审计', 'GET', '/v1/audit/export'], ['校验审计链', 'GET', '/v1/audit/verify']];
export default function TasksAudit(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-tasksaudit" data-page="TasksAudit"><h1>全部任务与审计</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
