import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions,type ActionItem} from "../lib/ui";
const GET=['/v1/workbench/bots', '/v1/employees/capabilities']; const ACTS:ActionItem[]=[['新建员工', 'POST', '/v1/workbench/bots', [{key:'name',label:'员工名',placeholder:'新员工名字',required:true}]]];
export default function MyEmployees(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-myemployees" data-page="MyEmployees"><h1>我的员工</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
