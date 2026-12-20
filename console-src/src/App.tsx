import {useEffect,useState,lazy,Suspense,ComponentType} from "react";
import {PAGES,PageDef} from "./pages/registry";
import {e4store} from "./lib/e4store";
import {applyFontFamily} from "./lib/e6store";
import {authFetch,authHeaders,localSession,AUTH_EXPIRED_EVENT} from "./auth";
import MobileNav from "./components/MobileNav";
import GlobalSearch from "./components/GlobalSearch";

/* 无账号墙（Hughes 2026-12-15 并入 V1.0.0）：没有账号/注册/登录屏，
   没有首次向导，没有离席锁屏。打开即静默取本机会话（回环直达）进
   控制台，工作台预建贾维斯 Bot 聊天自动打开。唯一关卡是未配模型时
   的「连模型」一屏，可跳过；跳过后直接进聊天，之后在模型管理里配。
   数据目录默认沿用/落默认，前端不提问。 */

function LoadingSkeleton({text}:{text:string}){return <div className="wb-page"><div className="wb-skeleton" role="status"><div className="wb-skeleton-line wb-skeleton-title"/><div className="wb-skeleton-line"/><div className="wb-skeleton-line wb-skeleton-short"/><span className="wb-skeleton-note">{text}</span></div></div>}

const MODEL_SKIP_KEY="jarvis.model.skip.v1";
const PROVIDERS=[
 {id:"deepseek",label:"DeepSeek",model:"deepseek-chat",key:true},
 {id:"openai",label:"OpenAI",model:"gpt-4o-mini",key:true},
 {id:"ollama",label:"本机 Ollama（免 Key）",model:"qwen2.5:3b",key:false},
 {id:"openai-compatible",label:"OpenAI 兼容接口",model:"",key:true},
];

function ModelGate({onDone}:{onDone:()=>void}){
 const[provider,setProvider]=useState("deepseek");
 const[model,setModel]=useState("deepseek-chat");
 const[apiKey,setApiKey]=useState("");
 const[baseUrl,setBaseUrl]=useState("");
 const[err,setErr]=useState("");
 const[busy,setBusy]=useState(false);
 const preset=PROVIDERS.find(x=>x.id===provider)||PROVIDERS[0];
 function pick(id:string){setProvider(id);const p=PROVIDERS.find(x=>x.id===id);if(p)setModel(p.model);setErr("")}
 function skip(){try{localStorage.setItem(MODEL_SKIP_KEY,"1")}catch{}onDone()}
 async function submit(){
  setErr("");setBusy(true);
  try{
   /* B-13 调用方清零：连模型一屏直写 Model Hub（唯一权威）——
      建供应商（Key 只加密落库、响应不回显）→ 建模型 → 设全局
      默认，与工作台「连接模型」同一账本，不再写旧配置中心。 */
   const adapter=provider==="openai-compatible"?"openai_compatible":provider;
   const call=async(path:string,method:string,body:any)=>{const r=await authFetch(path,{method,headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify(body)});const d:any=await r.json().catch(()=>({}));if(!r.ok)throw new Error((typeof d.detail==="string"?d.detail:d.detail?.message)||d.reason||"连接未成功，请检查模型名和 Key 后重试，也可以先跳过。");return d};
   const prov:any=await call("/api/v2/model-hub/providers","POST",{display_name:preset.label,adapter_type:adapter,auth_kind:preset.key?"api_key":"none",api_key:apiKey.trim()||undefined,base_url:baseUrl.trim()||undefined});
   const created:any=await call(`/api/v2/model-hub/providers/${encodeURIComponent(prov.provider_id)}/models`,"POST",{upstream_model_id:model.trim(),source:"manual"});
   await call("/api/v2/model-hub/global-default","PUT",{model_pk:created.model_pk});
   try{localStorage.removeItem(MODEL_SKIP_KEY)}catch{}onDone();return;
  }catch(e:any){setErr(e?.message||"连接未成功，请稍后重试，也可以先跳过。")}finally{setBusy(false)}
 }
 return <div className="wb-wizard"><div className="wb-wizard-card">
  <h2>连上模型，贾维斯就能回复了</h2>
  <p>这是唯一需要你填的一屏。填好点「连接并进入」，贾维斯聊天会自动打开；也可以先跳过，进控制台看看，之后在「模型管理」里再配。</p>
  <div className="os-field"><label htmlFor="model-provider">服务商</label>
   <select id="model-provider" value={provider} onChange={e=>pick(e.target.value)}>
    {PROVIDERS.map(p=><option key={p.id} value={p.id}>{p.label}</option>)}
   </select></div>
  <div className="os-field"><label htmlFor="model-name">模型名</label>
   <input id="model-name" value={model} onChange={e=>setModel(e.target.value)} placeholder="如 deepseek-chat"/></div>
  {preset.key&&<div className="os-field"><label htmlFor="model-key">API Key</label>
   <input id="model-key" type="password" value={apiKey} onChange={e=>setApiKey(e.target.value)} autoComplete="off" placeholder="只加密保存在这台机器上"/></div>}
  <div className="os-field"><label htmlFor="model-base">接口地址（可选）</label>
   <input id="model-base" value={baseUrl} onChange={e=>setBaseUrl(e.target.value)} placeholder="留空用服务商默认地址"/></div>
  {err&&<p role="alert" className="os-login-error">{err}</p>}
  <button className="wb-primary-btn" disabled={busy||!model.trim()} onClick={submit}>{busy?"正在连接…":"连接并进入"}</button>
  <p><button type="button" className="os-link" onClick={skip}>先跳过，直接进控制台</button></p>
 </div></div>;
}

const lazyCache=new Map<string,React.LazyExoticComponent<ComponentType>>();
function loadPage(def:PageDef){let c=lazyCache.get(def.id);if(!c){c=lazy(def.loader);lazyCache.set(def.id,c)}return c}
function applyE4Prefs(){try{applyFontFamily();const fs=e4store.fontSize;document.body.classList.toggle("wb-font-lg",fs==="大");document.body.classList.toggle("wb-font-xl",fs==="特大");const ns=e4store.nightSchedule;let dim=false;if(ns.enabled){const now=new Date();const cur=now.getHours()*60+now.getMinutes();const toMin=(t:string)=>{const[a,b]=t.split(":").map(Number);return a*60+b};const st=toMin(ns.start),en=toMin(ns.end);dim=st<=en?cur>=st&&cur<en:cur>=st||cur<en}document.body.classList.toggle("wb-night-dim",dim)}catch{}}

export default function App(){
 const[state,setState]=useState<"loading"|"ready"|"model"|"error">("loading");
 const[err,setErr]=useState("");
 const[page,setPage]=useState("workbench");
 useEffect(()=>{applyE4Prefs();const iv=setInterval(applyE4Prefs,60000);addEventListener("jarvis:e4prefs",applyE4Prefs);return()=>{clearInterval(iv);removeEventListener("jarvis:e4prefs",applyE4Prefs)}},[]);
 useEffect(()=>{
  const sync=()=>{const m=location.hash.match(/#\/p\/(\w+)/);setPage(m?m[1]:"workbench")};sync();addEventListener("hashchange",sync);
  (window as any).__jarvisNav=(id:string)=>{const target=`#/p/${id}`;if(location.hash!==target){location.hash=target;location.reload()}};
  let cancelled=false;
  const boot=async()=>{
   try{
    const r=await localSession();
    if(cancelled)return;
    let skipped=false;try{skipped=!!localStorage.getItem(MODEL_SKIP_KEY)}catch{}
    setState(r.needsModelSetup&&!skipped?"model":"ready");
   }catch(e:any){
    if(cancelled)return;
    setErr(e?.message||"贾维斯还没准备好，请稍后重试。");setState("error");
   }
  };
  boot();
  const onExpired=()=>{localSession().catch(()=>{})};
  addEventListener(AUTH_EXPIRED_EVENT,onExpired);
  return()=>{cancelled=true;removeEventListener("hashchange",sync);removeEventListener(AUTH_EXPIRED_EVENT,onExpired)};
 },[]);
 if(state==="loading")return <LoadingSkeleton text="正在打开贾维斯…"/>;
 if(state==="error")return <div className="wb-wizard"><div className="wb-wizard-card"><h2>还没打开贾维斯</h2><p role="alert">{err}</p><p>直达控制台只在本机可用：请在这台机器上从桌面图标打开贾维斯。数据都还在原目录，不会重建。</p><button className="wb-primary-btn" onClick={()=>location.reload()}>重试</button></div></div>;
 if(state==="model")return <ModelGate onDone={()=>setState("ready")}/>;
 const def=PAGES.find(x=>x.id===page);
 if(!def)return <div className="wb-page wb-page-missing"><h1>页面不存在</h1><p>没有找到这个页面，它可能已被改名或移除。</p><button className="wb-primary-btn" onClick={()=>{location.hash="#/p/workbench"}}>回工作台</button></div>;
 const C=loadPage(def);
 return <><a className="wb-skip-link" href="#wb-main">跳到主内容</a><GlobalSearch/><main id="wb-main" tabIndex={-1}><Suspense fallback={<LoadingSkeleton text="正在打开…"/>}><C/></Suspense></main><MobileNav/></>;
}
