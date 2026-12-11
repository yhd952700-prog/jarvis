import React,{useEffect,useState} from "react";
import {useApi} from "../lib/api";
import {authHeaders,authFetch} from "../auth";
import {States,EmptyState} from "../lib/ui";
/* E17 团队工作区控制台：权限页（真编辑器，非 DataView 透传）。
   后端 PATCH /v1/accounts/{principal}/permissions（见
   src/gateway/accounts.py + src/kernels/identity）：grant/revoke 两列，
   只能改自己可管理的位置（防提权）；无管理权时后端回中性 404，本页
   如实显示失败，不编造成功。角色预设只作参考，不直接套用。 */
type Member={principal:string;permissions:string[];status:string;created_at:string};
async function patchJson(path:string,body:unknown):Promise<any>{const r=await authFetch(path,{method:"PATCH",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify(body)});if(!r.ok){let detail="";try{const j=await r.json();detail=(j&&typeof j==="object"?(j.detail||j.message||""):"")||""}catch{}throw new Error(detail||`请求未成功（${r.status}），请稍后重试`)}return r.json()}
export default function MembersPermissions(){
 const membersQ=useApi('/v1/accounts');
 const rolesQ=useApi('/v1/accounts/roles');
 const membersData:any=membersQ.data;
 const members:Member[]=(membersData&&Array.isArray(membersData.members))?membersData.members:[];
 const rolesData:any=rolesQ.data;
 const scopes:string[]=(rolesData&&Array.isArray(rolesData.scopes))?rolesData.scopes:[];
 const roles:any[]=(rolesData&&Array.isArray(rolesData.roles))?rolesData.roles:[];
 const[sel,setSel]=useState("");
 const[checked,setChecked]=useState<string[]>([]);
 const[busy,setBusy]=useState(false);
 const[msg,setMsg]=useState("");
 const selected=members.find((m:Member)=>m.principal===sel);
 useEffect(()=>{if(selected){setChecked([...(selected.permissions||[])]);setMsg("")}else{setChecked([])}},[sel]);
 async function save(){if(!selected){setMsg("先选一位成员。");return}setBusy(true);setMsg("");try{const current=new Set(selected.permissions||[]);const next=new Set(checked);const grant=[...next].filter(s=>!current.has(s));const revoke=[...current].filter(s=>!next.has(s));if(!grant.length&&!revoke.length){setMsg("没有需要变更的权限。");return}const d:any=await patchJson(`/v1/accounts/${encodeURIComponent(selected.principal)}/permissions`,{grant,revoke});const updated=d&&d.account?d.account:null;if(updated){setChecked([...(updated.permissions||[])]);}setMsg(`已更新「${selected.principal}」的权限。`)}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy(false)}}
 const loading=membersQ.loading||rolesQ.loading;
 const error=membersQ.error||rolesQ.error;
 return <section className="wb-page wb-page-memberspermissions" data-page="MembersPermissions"><h1>成员与权限</h1>
 <p className="a3-sub">选一位成员，勾选他应有的权限后保存；保存只提交与当前权限的差集（授予 / 撤销）。只能改自己可管理的位置。</p>
 <States loading={loading} error={error} empty={!loading&&!error&&members.length===0}/>
 {members.length===0&&!loading&&!error&&<EmptyState text="还没有直接成员。"/>}
 {members.length>0&&<div className="a3-row"><label>成员<select value={sel} onChange={e=>setSel(e.target.value)}><option value="">选一位成员…</option>{members.map((m:Member)=><option key={m.principal} value={m.principal}>{m.principal}（{m.status||"—"}）</option>)}</select></label></div>}
 {selected&&<article className="a3-panel"><h2>{selected.principal}</h2>
  <p className="a3-sub">当前权限：{(selected.permissions||[]).length?(selected.permissions||[]).join("、"):"无"}</p>
  {scopes.length===0&&<p className="a3-sub">权限清单未加载，无法编辑。</p>}
  {scopes.length>0&&<div className="wb-page-actions">{scopes.map((s:string)=><label key={s} className="wb-act-check"><input type="checkbox" checked={checked.includes(s)} onChange={e=>setChecked(c=>e.target.checked?[...c,s]:c.filter(x=>x!==s))}/>{s}</label>)}</div>}
  <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy} onClick={save}>{busy?"保存中…":"保存权限"}</button><span role="status">{msg}</span></div>
 </article>}
 {roles.length>0&&<article className="a3-panel"><h2>角色预设（仅供参考）</h2><ul className="a3-list">{roles.map((r:any)=><li key={r.id} className="a3-card"><span className="a3-card-title">{r.id}</span><span className="a3-sub">{(r.permissions||[]).join("、")||"无权限"}</span></li>)}</ul></article>}
 </section>}
