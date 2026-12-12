import {useEffect,useState,lazy,Suspense,ComponentType} from "react";import {PAGES,PageDef} from "./pages/registry";import {e4store} from "./lib/e4store";import {applyFontFamily} from "./lib/e6store";import {fetchMe,getAuthConfig,getIdleLockStatus,loadSession,lockNow,login,selfRegister,registerRoot,setSessionLocked,AUTH_EXPIRED_EVENT} from "./auth";import {CLIENT_LABELS,detectClient} from "./lib/mode";import DesktopDownloadLink from "./components/DesktopDownloadLink";import MobileNav from "./components/MobileNav";import {TimezoneForm} from "./pages/TimezoneForm";import IdleLock from "./components/IdleLock";import GlobalSearch from "./components/GlobalSearch";
type Mode="bootstrap"|"login"|"register";
function Login({onDone}:{onDone:()=>void}){const[mode,setMode]=useState<Mode>("login");const[bootOpen,setBootOpen]=useState(false);const[cfg,setCfg]=useState<any>(null);const[u,setU]=useState("");const[p,setP]=useState("");const[err,setErr]=useState("");const[note,setNote]=useState("");const[recovery,setRecovery]=useState("");const[busy,setBusy]=useState(false);const[copied,setCopied]=useState(false);const[remember,setRemember]=useState(true);
 useEffect(()=>{getAuthConfig().then(c=>{setCfg(c);if(c&&(c.registration_open===true||c.registration?.open===true)){setBootOpen(true);setMode("bootstrap")}}).catch(()=>{})},[]);
 async function submit(){setErr("");setNote("");setBusy(true);
  try{
   if(mode==="bootstrap"){const r=await registerRoot(u.trim(),p);if(r.recoveryCode){setRecovery(r.recoveryCode);setNote("本机账号已创建。下面是恢复码，只显示这一次，请离线保存；保存好后点「进入工作台」。")}else{onDone()}return}
   if(mode==="register"){const r=await selfRegister(u.trim(),p);if(r.session){onDone();return}setNote(r.notice);if(r.recoveryCode)setRecovery(r.recoveryCode);setMode("login");return}
   await login(u.trim(),p,remember);onDone();
  }catch(e:any){setErr(e?.message||"登录未成功，请检查账号和密码后再试。")}finally{setBusy(false)}}
 /* R5 Fix-C (A-03): 恢复码内联展示补复制 / 下载按钮（形态仍为内联展示，
    不改回旧对话框——形态属留槽裁定事项）。 */
 async function copyRecovery(){try{await navigator.clipboard.writeText(recovery);setCopied(true);setTimeout(()=>setCopied(false),2000)}catch{const ta=document.createElement("textarea");ta.value=recovery;document.body.appendChild(ta);ta.select();try{document.execCommand("copy");setCopied(true);setTimeout(()=>setCopied(false),2000)}catch{setNote("复制失败，请手动复制")}ta.remove()}}
 function downloadRecovery(){const blob=new Blob(["恢复码（只显示这一次，请离线保存）：\n"+recovery+"\n"],{type:"text/plain;charset=utf-8"});const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="jarvis-recovery-code.txt";document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 const eligible=cfg?cfg.login_eligible_humans:null;const registered=cfg?cfg.registered_humans:null;
 return <div className="os-login" data-mode={mode}>
 <aside className="os-login-aside"><div className="os-login-aside-title">状态</div>
  <dl className="os-login-status">
   <div><dt>登录凭据</dt><dd>{cfg?(cfg.secret_store?.configured?"已配置":"未配置（无法登录）"):"读取中…"}</dd></div>
   <div><dt>可登录账号</dt><dd>{eligible===null||eligible===undefined?"—":String(eligible)}</dd></div>
   <div><dt>已登记账号</dt><dd>{registered===null||registered===undefined?"—":String(registered)}</dd></div>
   <div><dt>当前形态</dt><dd>{CLIENT_LABELS[detectClient()]}</dd></div>
  </dl>
  <p className="os-login-aside-note">这里是本机的登录状态：凭据未配置就无法登录，账号数以这里为准。</p>
  {bootOpen&&<p className="os-login-aside-note">这台机器还没有机主账号。先在右侧创建本机账号，创建好即可直接登录进入。</p>}
 </aside>
 <div className="os-login-card"><div className="os-login-brand"><img src="/jarvis-soft-companion-icon.png" alt="JARVIS 吉祥物" width={48}/><h1 className="os-login-title">Jarvis · 贾维斯</h1><p className="os-login-sub">{mode==="bootstrap"?"首次使用 · 初始化本机":mode==="register"?"创建账户":"欢迎回来"}</p></div>
 {mode!=="bootstrap"&&<div className="os-login-tabs" role="tablist" aria-label="登录或创建账户"><button role="tab" aria-selected={mode==="login"} onClick={()=>{setMode("login");setErr("")}}>登录</button><button role="tab" aria-selected={mode==="register"} onClick={()=>{setMode("register");setErr("")}}>创建账户</button></div>}
 {mode==="bootstrap"&&<p className="os-login-sub">这台机器还没有账号。创建的第一个账号就是机主账号，创建后直接进入系统。</p>}
 <div className="os-field"><label htmlFor="login-principal">账号</label><input id="login-principal" value={u} onChange={e=>setU(e.target.value)} autoComplete="username"/></div>
 <div className={"os-field"+(err?" os-field-error":"")}><label htmlFor="login-password">密码</label><input id="login-password" type="password" value={p} onChange={e=>setP(e.target.value)} autoComplete={mode==="login"?"current-password":"new-password"} onKeyDown={e=>{if(e.key==="Enter"&&!busy)submit()}}/></div>
 {mode==="login"&&<div className="os-field os-remember"><label><input type="checkbox" checked={remember} onChange={e=>setRemember(e.target.checked)}/> 记住我（在已安装的桌面端 / 手机端保持登录）</label></div>}{err&&<p role="alert" className="os-login-error"><span className="os-login-error-icon" aria-hidden="true">!</span>{err}</p>}{note&&<p role="status">{note}</p>}
 {recovery&&<div className="os-recovery"><p>恢复码（只显示这一次，请离线保存）：</p><code>{recovery}</code><div className="wb-empty-actions"><button type="button" className="wb-quiet-btn" onClick={copyRecovery}>{copied?"已复制":"复制恢复码"}</button><button type="button" className="wb-quiet-btn" onClick={downloadRecovery}>下载恢复材料</button></div></div>}
 {recovery&&mode==="bootstrap"?<button className="wb-primary-btn" onClick={onDone}>我已保存，进入工作台</button>:<button className="wb-primary-btn" disabled={busy} onClick={submit}>{mode==="login"?"登录":mode==="register"?"创建账户":"创建本机账号"}</button>}
 {bootOpen&&mode!=="bootstrap"&&<p><button type="button" className="os-link" onClick={()=>setMode("bootstrap")}>首次使用，创建本机账号</button></p>}
 <p><DesktopDownloadLink/></p>
 <p className="os-login-foot">登录即代表同意以同一账号在各端使用。</p></div></div>}
/* R5 Fix-C (R-13/F07): 加载回退骨架屏（加载面一律先出骨架块 + 进度文字）。 */
function LoadingSkeleton({text}:{text:string}){return <div className="wb-page"><div className="wb-skeleton" role="status"><div className="wb-skeleton-line wb-skeleton-title"/><div className="wb-skeleton-line"/><div className="wb-skeleton-line wb-skeleton-short"/><span className="wb-skeleton-note">{text}</span></div></div>}
function Wizard({onDone}:{onDone:()=>void}){return <div className="wb-wizard"><div className="wb-wizard-card"><h2>欢迎使用贾维斯</h2><p>先确认你的时区，这样提醒和安排的时间才准确。</p><TimezoneForm/><button className="wb-primary-btn" onClick={()=>{localStorage.setItem("jarvis.wizard.done.v1","1");onDone()}}>完成，进入工作台</button></div></div>}
const lazyCache=new Map<string,React.LazyExoticComponent<ComponentType>>();
function loadPage(def:PageDef){let c=lazyCache.get(def.id);if(!c){c=lazy(def.loader);lazyCache.set(def.id,c)}return c}
/* E4 子批 3：396 字号 + 395 夜间变暗——读 e4store 偏好，作用于 body（全站生效）；60 秒复核一次夜间窗口，设置页改偏好后发 jarvis:e4prefs 事件即时生效。 */
function applyE4Prefs(){try{applyFontFamily();const fs=e4store.fontSize;document.body.classList.toggle("wb-font-lg",fs==="大");document.body.classList.toggle("wb-font-xl",fs==="特大");const ns=e4store.nightSchedule;let dim=false;if(ns.enabled){const now=new Date();const cur=now.getHours()*60+now.getMinutes();const toMin=(t:string)=>{const[a,b]=t.split(":").map(Number);return a*60+b};const st=toMin(ns.start),en=toMin(ns.end);dim=st<=en?cur>=st&&cur<en:cur>=st||cur<en}document.body.classList.toggle("wb-night-dim",dim)}catch{}}
export default function App(){const[authed,setAuthed]=useState<boolean|null>(null);const[page,setPage]=useState("workbench");const[wizardDone,setWizardDone]=useState(()=>!!localStorage.getItem("jarvis.wizard.done.v1"));const[locked,setLocked]=useState(false);const[principal,setPrincipal]=useState("");
 useEffect(()=>{applyE4Prefs();const iv=setInterval(applyE4Prefs,60000);addEventListener("jarvis:e4prefs",applyE4Prefs);return()=>{clearInterval(iv);removeEventListener("jarvis:e4prefs",applyE4Prefs)}},[]);
 useEffect(()=>{const sync=()=>{const m=location.hash.match(/#\/p\/(\w+)/);setPage(m?m[1]:"workbench")};sync();addEventListener("hashchange",sync);
 (window as any).__jarvisNav=(id:string)=>{const target=`#/p/${id}`;if(location.hash!==target){location.hash=target;location.reload()}};
 fetchMe().then(()=>setAuthed(true)).catch((e:any)=>{if(e?.status===423){setSessionLocked(true);setLocked(true);setAuthed(true)}else setAuthed(false)});const onExpired=()=>{setLocked(false);setAuthed(false)};addEventListener(AUTH_EXPIRED_EVENT,onExpired);return()=>{removeEventListener("hashchange",sync);removeEventListener(AUTH_EXPIRED_EVENT,onExpired)}},[]);
 /* 离席锁（R7-W1 附录 B 第 383 项）：本地闲置计时 + 服务端锁状态轮询。
    分工（实测定稿）：锁定“决定”对控制台会话来自本计时器——服务端
    无法区分用户操作与控制台后台轮询（健康条 30 秒、用量 60 秒均走
    require_bearer_payload 且 touch），轮询不 touch 反而会把静读页面
    的用户误锁；服务端自动锁是后备（API 客户端、冻结/关闭的页签停
    止请求后触发）。锁“状态”一律由后端强制：锁定后任何已认证请求
    回 423，锁屏只是它的表现层。活动（指针/键盘/滚轮/触摸）重置
    计时；闲置超 timeout 即调 lock 端点并弹锁屏；任意请求回 423
    SESSION_LOCKED 时 api.ts 派发 jarvis:session-locked，同样弹屏。
    P2(d)：解锁后回工作台（只去遮罩会把用户留在锁前页面；改 hash + setPage，不 reload，不丢进行中的事）。 */
 useEffect(()=>{if(!authed)return;setPrincipal(loadSession()?.principal??"");
  let last=Date.now();let timeoutMs=900000;let tick=0;
  const bump=()=>{last=Date.now()};
  const evs=["pointerdown","keydown","wheel","touchstart"] as const;
  evs.forEach(e=>addEventListener(e,bump,{passive:true}));
  const onLocked=()=>{setSessionLocked(true);setLocked(true)};
  addEventListener("jarvis:session-locked",onLocked);
  getIdleLockStatus().then(s=>{timeoutMs=(s.idle_timeout_seconds||900)*1000;if(s.locked){setSessionLocked(true);setLocked(true)}}).catch(()=>{});
  const timer=setInterval(async()=>{
   tick++;
   if(tick%6===0){try{const s=await getIdleLockStatus();timeoutMs=(s.idle_timeout_seconds||900)*1000;if(s.locked){setSessionLocked(true);setLocked(true);return}}catch{}}
   if(Date.now()-last>=timeoutMs){try{await lockNow()}catch{}setSessionLocked(true);setLocked(true)}
  },5000);
  return()=>{clearInterval(timer);evs.forEach(e=>removeEventListener(e,bump));removeEventListener("jarvis:session-locked",onLocked)}},[authed]);
 if(authed===null)return <LoadingSkeleton text="正在打开贾维斯…"/>; if(!authed)return <Login onDone={()=>setAuthed(true)}/>;
 if(!wizardDone)return <Wizard onDone={()=>setWizardDone(true)}/>;
 const def=PAGES.find(x=>x.id===page);if(!def)return <div className="wb-page wb-page-missing"><h1>页面不存在</h1><p>没有找到这个页面，它可能已被改名或移除。</p><button className="wb-primary-btn" onClick={()=>{location.hash="#/p/workbench"}}>回工作台</button></div>;const C=loadPage(def);return <>{locked&&<IdleLock principal={principal} onUnlocked={()=>{setSessionLocked(false);setLocked(false);if(location.hash!=="#/p/workbench"){location.hash="#/p/workbench"}setPage("workbench")}} onLogout={()=>{setSessionLocked(false);setLocked(false);setAuthed(false)}}/>}<a className="wb-skip-link" href="#wb-main">跳到主内容</a><GlobalSearch/><main id="wb-main" tabIndex={-1}><Suspense fallback={<LoadingSkeleton text="正在打开…"/>}><C/></Suspense></main><MobileNav/></>}
