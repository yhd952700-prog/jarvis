import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions} from "../lib/ui";
const GET=['/v1/owner/host-command/allowlist']; const ACTS:[string,string,string][]=[['新增允许项', 'POST', '/v1/owner/host-command/allowlist'], ['回滚', 'POST', '/v1/owner/host-command/allowlist/rollback']];
export default function Allowlist(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-allowlist" data-page="Allowlist"><h1>主机命令白名单</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
