import { authFetch } from "./auth";
export { authHeaders, authFetch, getToken, loadSession, clearSession } from "./auth";
export async function api(path:string,init:RequestInit={}){const headers=new Headers(init.headers);if(init.body&&!headers.has("Content-Type"))headers.set("Content-Type","application/json");const r=await authFetch(path,{...init,headers});if(r.status===423)throw new Error(`会话已锁定（423），请重新认证后继续。`);if(!r.ok)throw new Error(`请求未成功（${r.status}）`);const t=await r.text();try{return JSON.parse(t)}catch{return t}}
export const THEME_KEY="jarvis.theme.mode.v1";
/* P2(e)② 关联缺陷：默认与未来主题 overlay 一致（future）——旧默认
   classic 会在首载挂载时写 classic 并摘掉 jf-on；切换按 overlay
   契约重载页面（classic 时 overlay early return，只加 jf-on 永不
   创建舞台/#jf-tabs）。同值同步不重载，避免挂载循环。 */
export function getTheme(){return localStorage.getItem(THEME_KEY)||"future"}
export function setTheme(m:string){const prev=localStorage.getItem(THEME_KEY);localStorage.setItem(THEME_KEY,m);document.body.classList.toggle("jf-on",m==="future");if(prev&&prev!==m)location.reload()}
