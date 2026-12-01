import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions,Skeleton} from "../lib/ui";
/* R5 Fix-C (A-13): 用量页补数字——/v1/ops/layer0（今日用量 today_tokens）
   与 /v1/ops/unit-cost（每个助手的成本），经 Extra + DataView 展示。 */
const GET=['/v1/a3m/me/export','/v1/ops/layer0','/v1/ops/unit-cost']; const ACTS:[string,string,string][]=[['导出我的数据', 'GET', '/v1/accounts/export/all'], ['查看我的用量规则', 'GET', '/v1/a3m/me/usage-policy']];
export default function MyData(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-mydata" data-page="MyData"><h1>我的数据</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);const title=path==="/v1/ops/layer0"?"用量":path==="/v1/ops/unit-cost"?"每个助手的成本":"";if(q.loading)return <Skeleton/>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <div>{title?<h2>{title}</h2>:null}<DataView data={q.data}/></div>}
