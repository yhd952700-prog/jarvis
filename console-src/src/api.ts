import { authHeaders } from "./auth";
export { authHeaders, getToken, loadSession, clearSession } from "./auth";
export async function api(path:string,init:RequestInit={}){const headers=authHeaders(init.headers);if(init.body&&!headers.has("Content-Type"))headers.set("Content-Type","application/json");const r=await fetch(path,{credentials:"include",...init,headers});if(r.status===423){let code="";try{code=(await r.clone().json())?.code||""}catch{}if(code==="SESSION_LOCKED")dispatchEvent(new CustomEvent("jarvis:session-locked"));throw new Error(`会话已锁定（423），请重新认证后继续。`)}if(!r.ok)throw new Error(`请求未成功（${r.status}）`);const t=await r.text();try{return JSON.parse(t)}catch{return t}}
export const THEME_KEY="jarvis.theme.mode.v1";
export function getTheme(){return localStorage.getItem(THEME_KEY)||"classic"}
export function setTheme(m:string){localStorage.setItem(THEME_KEY,m);document.body.classList.toggle("jf-on",m==="future")}
