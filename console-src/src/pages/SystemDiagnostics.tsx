import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions} from "../lib/ui";
const GET=['/v1/identity/summary', '/v1/identity/principals', '/v1/identity/permissions']; const ACTS:[string,string,string][]=[['健康检查', 'GET', '/v1/health']];
export default function SystemDiagnostics(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-systemdiagnostics" data-page="SystemDiagnostics"><h1>系统状态</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
