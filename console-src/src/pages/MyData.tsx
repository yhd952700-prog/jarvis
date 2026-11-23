import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions} from "../lib/ui";
const GET=['/v1/a3m/me/export']; const ACTS:[string,string,string][]=[['导出我的数据', 'GET', '/v1/accounts/export/all'], ['查看我的用量规则', 'GET', '/v1/a3m/me/usage-policy']];
export default function MyData(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-mydata" data-page="MyData"><h1>我的数据</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
