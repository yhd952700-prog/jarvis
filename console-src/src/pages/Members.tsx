import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions,type ActionItem} from "../lib/ui";
const GET=['/v1/accounts', '/v1/accounts/tree']; const ACTS:ActionItem[]=[['新建成员', 'POST', '/v1/accounts/register', [{key:'principal',label:'账号',placeholder:'成员账号名',required:true},{key:'password',label:'密码',placeholder:'至少 8 位',type:'password',required:true},{key:'display_name',label:'显示名'}]], ['查看角色', 'GET', '/v1/accounts/roles']];
export default function Members(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-members" data-page="Members"><h1>成员</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
