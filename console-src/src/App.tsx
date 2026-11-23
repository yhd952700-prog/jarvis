
import {useEffect,useState,lazy,Suspense} from "react";import {PAGES} from "./pages/registry";import {api} from "./api";import {TimezoneForm} from "./pages/TimezoneForm";
function Login({onDone}:{onDone:()=>void}){const[mode,setMode]=useState("login");const[u,setU]=useState("");const[p,setP]=useState("");const[err,setErr]=useState("");
 async function submit(){try{await api(mode==="login"?"/v1/auth/login":"/v1/accounts/self-register",{method:"POST",body:JSON.stringify({username:u,password:p})});onDone()}catch(e:any){setErr("登录未成功，请检查账号和密码后再试。")}}
 return <div className="os-login" data-mode={mode}><aside className="os-login-aside"><div className="os-login-aside-brand"><img src="/xiaotie.webp" alt="" width={40}/><div><div className="os-login-aside-title">贾维斯</div><div className="os-login-aside-en">Jarvis</div></div></div></aside>
 <div className="os-login-card"><div className="os-login-brand"><img src="/xiaotie.webp" alt="小铁" width={48}/><h1 className="os-login-title">Jarvis · 贾维斯</h1><p className="os-login-sub">欢迎回来</p></div>
 <div className="os-login-tabs" role="tablist" aria-label="登录或创建账户"><button role="tab" aria-selected={mode==="login"} onClick={()=>setMode("login")}>登录</button><button role="tab" aria-selected={mode==="register"} onClick={()=>setMode("register")}>创建账户</button></div>
 <label>账号<input value={u} onChange={e=>setU(e.target.value)}/></label><label>密码<input type="password" value={p} onChange={e=>setP(e.target.value)}/></label>{err&&<p role="alert">{err}</p>}
 <button className="wb-primary-btn" onClick={submit}>{mode==="login"?"登录":"创建账户"}</button>
 <p><a href="https://github.com/yhd952700-prog/YHD/releases/latest" target="_blank" rel="noreferrer">下载 Windows 桌面版</a></p>
 <p className="os-login-foot">登录即代表同意以同一账号在各端使用。</p></div></div>}
function Wizard({onDone}:{onDone:()=>void}){return <div className="wb-wizard"><h2>欢迎使用贾维斯</h2><p>先确认你的时区，这样提醒和安排的时间才准确。</p><TimezoneForm/><button className="wb-primary-btn" onClick={()=>{localStorage.setItem("jarvis.wizard.done.v1","1");onDone()}}>完成，进入工作台</button></div>}
export default function App(){const[authed,setAuthed]=useState<boolean|null>(null);const[page,setPage]=useState("workbench");
 useEffect(()=>{const sync=()=>{const m=location.hash.match(/#\/p\/(\w+)/);setPage(m?m[1]:"workbench")};sync();addEventListener("hashchange",sync);(window as any).__jarvisNav=(id:string)=>{location.hash=`#/p/${id}`};api("/v1/auth/me").then(()=>setAuthed(true)).catch(()=>setAuthed(false));return()=>removeEventListener("hashchange",sync)},[]);
 if(authed===null)return <p>正在打开贾维斯…</p>; if(!authed)return <Login onDone={()=>setAuthed(true)}/>;
 if(!localStorage.getItem("jarvis.wizard.done.v1"))return <Wizard onDone={()=>setPage("workbench")}/>;
 const def=PAGES.find(x=>x.id===page)||PAGES[0];const C=lazy(def.loader);return <Suspense fallback={<p>正在打开…</p>}><C/></Suspense>}
