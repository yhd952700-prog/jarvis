import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions} from "../lib/ui";
const GET=['/v1/dashboard/summary', '/v1/dashboard/activity', '/v1/dashboard/roster']; const ACTS:[string,string,string][]=[['查看待审批', 'GET', '/v1/policy/approvals/pending'], ['生产预检', 'GET', '/v1/production/preflight']];
export default function Overview(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-overview" data-page="Overview"><h1>总览</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
