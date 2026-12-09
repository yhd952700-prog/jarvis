import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions,type ActionItem} from "../lib/ui";
const GET=['/v1/accounts/totp/status', '/v1/auth/me']; const ACTS:ActionItem[]=[['开始设置两步验证', 'POST', '/v1/accounts/totp/setup/start'], ['关闭两步验证', 'POST', '/v1/accounts/totp/disable', [{key:'code',label:'验证码或备用码',placeholder:'6 位验证码或一张备用码',required:true}]], ['重新生成备用码', 'POST', '/v1/accounts/totp/backup-codes/regenerate'], ['退出全部设备', 'POST', '/v1/auth/logout-all']];
export default function MyAccountSecurity(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-myaccountsecurity" data-page="MyAccountSecurity"><h1>我的账号与安全</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
