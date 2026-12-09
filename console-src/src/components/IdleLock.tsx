import {useState} from "react";import {authHeaders,clearSession,unlockSession} from "../auth";
export default function IdleLock({principal,onUnlocked,onLogout}:{principal:string;onUnlocked:()=>void;onLogout:()=>void}){
 const[secret,setSecret]=useState("");const[totp,setTotp]=useState("");const[needTotp,setNeedTotp]=useState(false);const[err,setErr]=useState("");const[busy,setBusy]=useState(false);
 async function submit(){
  setErr("");setBusy(true);
  try{
   const s=await unlockSession(secret,needTotp?totp:undefined);
   void s;setSecret("");setTotp("");onUnlocked();
  }catch(e:any){
   const msg=String(e?.message||"");
   if(/TOTP_REQUIRED/.test(msg)){setNeedTotp(true);setErr("该账号开启了双重验证，请输入验证器验证码。")}
   else if(/TOTP_INVALID/.test(msg)){setNeedTotp(true);setErr("验证码不正确，请重新输入。")}
   else setErr(msg||"解锁未成功，请检查密码后再试。");
  }finally{setBusy(false)}}
 async function logout(){try{await fetch("/v1/auth/logout",{method:"POST",headers:authHeaders({"Content-Type":"application/json"})})}catch{}clearSession();onLogout()}
 return <div className="os-lock" role="dialog" aria-modal="true" aria-labelledby="os-lock-title">
  <div className="os-lock-card">
   <img src="/jarvis-soft-companion-icon.png" alt="JARVIS 吉祥物" width={48}/>
   <h1 id="os-lock-title">会话已锁定</h1>
   <p className="os-lock-sub">离开太久了，请重新认证后继续。{principal?`当前账号：${principal}`:""}</p>
   <div className="os-field"><label htmlFor="lock-password">密码</label><input id="lock-password" type="password" value={secret} onChange={e=>setSecret(e.target.value)} autoComplete="current-password" onKeyDown={e=>{if(e.key==="Enter"&&!busy)submit()}}/></div>
   {needTotp&&<div className="os-field"><label htmlFor="lock-totp">双重验证码</label><input id="lock-totp" value={totp} onChange={e=>setTotp(e.target.value)} inputMode="numeric" autoComplete="one-time-code" onKeyDown={e=>{if(e.key==="Enter"&&!busy)submit()}}/></div>}
   {err&&<p role="alert" className="os-login-error"><span className="os-login-error-icon" aria-hidden="true">!</span>{err}</p>}
   <button className="wb-primary-btn" disabled={busy||!secret} onClick={submit}>{busy?"正在验证…":"解锁继续"}</button>
   <p><button type="button" className="os-link" onClick={logout}>退出登录，换个账号</button></p>
   <p className="os-login-foot">解锁不会退出登录，也不会丢掉正在做的事情。</p>
  </div>
 </div>}
