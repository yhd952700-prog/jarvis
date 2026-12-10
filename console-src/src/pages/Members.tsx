import React from "react";
import {useApi} from "../lib/api";
import {States,EmptyState,Actions,type ActionItem} from "../lib/ui";
/* E17 团队工作区控制台：成员列表（真表，非 DataView 透传）。
   后端 GET /v1/accounts（见 src/gateway/accounts.py）：只返回直接成员
   （向当前账号汇报的账号），成员只能看到自己的数据；整棵树只走
   /v1/accounts/tree（仅根账号可用）。本页如实呈现该口径，不编造成员。 */
const ACTS:ActionItem[]=[['新建成员', 'POST', '/v1/accounts/register', [{key:'principal',label:'账号',placeholder:'成员账号名',required:true},{key:'password',label:'密码',placeholder:'至少 8 位',type:'password',required:true},{key:'display_name',label:'显示名'}]], ['查看角色', 'GET', '/v1/accounts/roles']];
type Member={principal:string;permissions:string[];status:string;created_at:string};
function fmtTime(v:string){if(!v)return "—";try{return new Date(v).toLocaleString()}catch{return v}}
export default function Members(){
 const q=useApi('/v1/accounts');
 const data:any=q.data;
 const members:Member[]=(data&&Array.isArray(data.members))?data.members:[];
 return <section className="wb-page wb-page-members" data-page="Members"><h1>成员</h1>
 <p className="a3-sub">团队工作区：只显示直接成员（向你汇报的账号）。成员只能看到自己的数据；完整层级树只在根账号的成员树接口可见。</p>
 <States loading={q.loading} error={q.error} empty={!q.loading&&!q.error&&members.length===0}/>
 {members.length===0&&!q.loading&&!q.error&&<EmptyState text="还没有直接成员。"/>}
 {members.length>0&&<table className="wb-table"><thead><tr><th>账号</th><th>状态</th><th>权限</th><th>创建时间</th></tr></thead><tbody>{members.map((m:Member)=><tr key={m.principal}><td>{m.principal}</td><td>{m.status||"—"}</td><td>{(m.permissions||[]).length?(m.permissions||[]).join("、"):"无"}</td><td>{fmtTime(m.created_at)}</td></tr>)}</tbody></table>}
 {!q.loading&&!q.error&&<p className="a3-sub">共 {data?.count??members.length} 人。</p>}
 <div className="wb-page-actions"><a className="wb-quiet-btn" href="#/p/MembersPermissions">成员与权限</a><a className="wb-quiet-btn" href="#/p/SharedThreads">共享话题</a></div>
 <Actions items={ACTS}/></section>}
