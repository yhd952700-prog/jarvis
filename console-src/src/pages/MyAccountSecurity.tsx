import React from "react";
import {api,useApi} from "../lib/api";
import {clearSession,loadSession} from "../auth";
import {States,DataView} from "../lib/ui";
import {fmtDate} from "../lib/e6store";
/* E6 子批 1：551 账号设置 / 552 密码修改 / 553 双重验证 / 554 登录设备 / 555 退出登录。
   后端：GET /v1/auth/me、POST /v1/accounts/{principal}/password（自助改密需当前密码，
   改后吊销旧令牌）、TOTP 全套、登录审计、POST /v1/auth/logout(-all)。 */
export default function MyAccountSecurity(){
 const me=useApi("/v1/auth/me");
 const totp=useApi("/v1/accounts/totp/status");
 const logins=useApi("/v1/audit/events?action=login&limit=50&reverse=true");
 const [msg,setMsg]=React.useState("");
 const [cur,setCur]=React.useState("");const [next,setNext]=React.useState("");const [next2,setNext2]=React.useState("");
 const [setup,setSetup]=React.useState<any>(null);const [code,setCode]=React.useState("");
 const [backup,setBackup]=React.useState<string[]>([]);
 const session=loadSession();
 const principal=(me.data as any)?.principal||session?.principal||"";
 const events:any[]=(logins.data as any)?.events||(Array.isArray(logins.data)?logins.data:[]);
 async function changePassword(){
  if(next.length<8){setMsg("密码修改：新密码至少 8 位。");return}
  if(next!==next2){setMsg("密码修改：两次输入的新密码不一致。");return}
  try{await api(`/v1/accounts/${encodeURIComponent(principal)}/password`,{method:"POST",body:JSON.stringify({password:next,current_password:cur})});
   setCur("");setNext("");setNext2("");setMsg("密码已修改，旧登录令牌已吊销，请重新登录。");
   setTimeout(()=>{clearSession();location.hash="#/p/workbench";location.reload()},1200);
  }catch(e:any){setMsg("密码修改未成功："+(e.message||"请核对当前密码后重试"))}}
 async function startTotp(){try{const r:any=await api("/v1/accounts/totp/setup/start",{method:"POST",body:"{}"});setSetup(r);setMsg("双重验证设置已开始：用验证器扫码或手动输入密钥，再填 6 位验证码确认。")}catch(e:any){setMsg("开始设置未成功："+(e.message||"请稍后重试"))}}
 async function confirmTotp(){try{const r:any=await api("/v1/accounts/totp/setup/confirm",{method:"POST",body:JSON.stringify({code})});setBackup(r.backup_codes||[]);setSetup(null);setCode("");setMsg("双重验证已开启。请保存备用码（只显示这一次）。")}catch(e:any){setMsg("确认未成功："+(e.message||"验证码不正确"))}}
 async function disableTotp(){try{await api("/v1/accounts/totp/disable",{method:"POST",body:JSON.stringify({code})});setCode("");setMsg("双重验证已关闭，刷新后状态更新。")}catch(e:any){setMsg("关闭未成功："+(e.message||"请填验证码或备用码"))}}
 async function regenBackup(){try{const r:any=await api("/v1/accounts/totp/backup-codes/regenerate",{method:"POST",body:"{}"});setBackup(r.backup_codes||[]);setMsg("备用码已重新生成（旧备用码作废，只显示这一次）。")}catch(e:any){setMsg("重新生成未成功："+(e.message||"请稍后重试"))}}
 async function logout(all:boolean){
  try{await api(all?"/v1/auth/logout-all":"/v1/auth/logout",{method:"POST",body:JSON.stringify({refresh_token:session?.refreshToken||undefined})})}catch{/* 本地仍清会话 */}
  clearSession();location.hash="#/p/workbench";location.reload()}
 const totpOn=!!(totp.data as any)?.enabled;
 return <section className="wb-page wb-page-myaccountsecurity" data-page="MyAccountSecurity"><h1>我的账号与安全</h1>
 <h2>账号设置（551）</h2>
 <States loading={me.loading} error={me.error} empty={!me.loading&&!me.error&&me.data==null}/><DataView data={me.data}/>
 <h2>密码修改（552）</h2>
 <p className="a3-sub">自助改密需当前密码；新密码至少 8 位。改密后旧登录令牌立即吊销，需重新登录。</p>
 <div className="a3-row"><label>当前密码<input type="password" aria-label="当前密码" autoComplete="current-password" value={cur} onChange={e=>setCur(e.target.value)}/></label>
 <label>新密码<input type="password" aria-label="新密码" autoComplete="new-password" value={next} onChange={e=>setNext(e.target.value)}/></label>
 <label>再输一次新密码<input type="password" aria-label="再输一次新密码" autoComplete="new-password" value={next2} onChange={e=>setNext2(e.target.value)}/></label>
 <button type="button" className="wb-primary-btn" onClick={changePassword}>修改密码</button></div>
 <h2>双重验证（553）</h2>
 {totp.loading?<p className="a3-sub">双重验证状态读取中…</p>:totp.error?<div className="wb-notice" role="alert">{totp.error}</div>:
 <p className="a3-sub" role="status">双重验证：{totpOn?"已开启":"未开启"}{(totp.data as any)?.has_pending?"（有待确认的设置）":""}。</p>}
 {!totpOn&&!setup&&<div className="wb-page-actions"><button type="button" className="wb-primary-btn" onClick={startTotp}>开始设置两步验证</button></div>}
 {setup&&<div aria-label="双重验证设置">
  {setup.qr_svg_data_uri&&<img alt="双重验证二维码" src={setup.qr_svg_data_uri} width={180}/>}
  <p className="a3-sub">手动密钥：<code>{setup.secret}</code>（确认前不生效，10 分钟内确认）</p>
  <div className="a3-row"><label>6 位验证码<input aria-label="双重验证验证码" inputMode="numeric" value={code} onChange={e=>setCode(e.target.value)}/></label>
  <button type="button" className="wb-primary-btn" onClick={confirmTotp}>确认开启双重验证</button></div></div>}
 {totpOn&&<div className="a3-row"><label>验证码或备用码<input aria-label="关闭双重验证验证码" value={code} onChange={e=>setCode(e.target.value)}/></label>
 <button type="button" className="wb-quiet-btn" onClick={disableTotp}>关闭两步验证</button>
 <button type="button" className="wb-quiet-btn" onClick={regenBackup}>重新生成备用码</button></div>}
 {backup.length>0&&<div aria-label="备用码"><p className="a3-sub">备用码（只显示这一次，请离线保存）：</p><ul>{backup.map(c=><li key={c}><code>{c}</code></li>)}</ul></div>}
 <h2>登录设备（554）</h2>
 <p className="a3-sub">当前设备：{session?`${session.client||"web"} · 账号 ${session.principal} · 登录有效期至 ${session.expiresAt?fmtDate(session.expiresAt):"—"}`:"无本地会话"}。后端无设备清单端点，下表为最近登录审计记录；「退出全部设备」吊销全部令牌。</p>
 {logins.loading?<p className="a3-sub">登录记录读取中…</p>:logins.error?<div className="wb-notice" role="alert">{logins.error}</div>:events.length===0?<p className="a3-sub">近期没有登录事件记录。</p>:
 <table className="wb-table"><thead><tr><th>时间</th><th>账号</th><th>结果</th></tr></thead><tbody>{events.slice(0,10).map((e:any,i:number)=><tr key={i}><td>{fmtDate(e.timestamp)}</td><td>{e.principal_id||"—"}</td><td>{e.outcome||"—"}</td></tr>)}</tbody></table>}
 <h2>扫码登录（390）</h2>
 <div className="wb-page-actions"><button className="wb-quiet-btn" disabled title="未接入：后端无扫码登录端点">扫码登录</button></div>
 <p className="a3-sub">扫码登录未接入：后端无二维码登录端点（openapi 核查无 QR 相关路由），只有账号密码 + 恢复码登录。</p>
 <h2>退出登录（555）</h2>
 <div className="wb-page-actions">
 <button type="button" className="wb-primary-btn" onClick={()=>logout(false)}>退出登录</button>
 <button type="button" className="wb-quiet-btn" onClick={()=>logout(true)}>退出全部设备</button>
 <span role="status">{msg}</span></div>
 </section>}
