import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions,type ActionItem} from "../lib/ui";
const GET=['/v1/accounts/totp/status', '/v1/auth/me']; const ACTS:ActionItem[]=[['开始设置两步验证', 'POST', '/v1/accounts/totp/setup/start'], ['关闭两步验证', 'POST', '/v1/accounts/totp/disable', [{key:'code',label:'验证码或备用码',placeholder:'6 位验证码或一张备用码',required:true}]], ['重新生成备用码', 'POST', '/v1/accounts/totp/backup-codes/regenerate'], ['退出全部设备', 'POST', '/v1/auth/logout-all']];
export default function MyAccountSecurity(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-myaccountsecurity" data-page="MyAccountSecurity"><h1>我的账号与安全</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/><SecurityExtras/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
function SecurityExtras(){
 const logins=useApi("/v1/audit/events?action=login&limit=50&reverse=true");
 const events:any[]=(logins.data as any)?.events||(Array.isArray(logins.data)?logins.data:[]);
 return <>
 <h2>扫码登录（390）</h2>
 <div className="wb-page-actions"><button className="wb-quiet-btn" disabled title="未接入：后端无扫码登录端点">扫码登录</button></div>
 <p className="a3-sub">扫码登录未接入：后端无二维码登录端点（openapi 核查无 QR 相关路由），只有账号密码 + 恢复码登录。</p>
 <h2>登录提醒（391）</h2>
 <p className="a3-sub">最近的登录审计事件（GET /v1/audit/events?action=login）。</p>
 {logins.loading?<p className="a3-sub">登录记录读取中…</p>:logins.error?<div className="wb-notice" role="alert">{logins.error}</div>:events.length===0?<p className="a3-sub">近期没有登录事件记录。</p>:<table className="wb-table"><thead><tr><th>时间</th><th>账号</th><th>结果</th></tr></thead><tbody>{events.slice(0,10).map((e:any,i:number)=><tr key={i}><td>{e.timestamp?new Date(typeof e.timestamp==="number"?e.timestamp*1000:e.timestamp).toLocaleString():"—"}</td><td>{e.principal_id||"—"}</td><td>{e.outcome||"—"}</td></tr>)}</tbody></table>}
 </>}

