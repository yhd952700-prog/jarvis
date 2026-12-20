import React from "react";
import {useApi,api} from "../lib/api";
import {authHeaders,authFetch} from "../auth";
import {getIdleLockStatus,loadSession,lockNow,setIdleLockTimeout} from "../auth";
import {States,DataView} from "../lib/ui";
import {TimezoneForm} from "./TimezoneForm";
import {VaultSection} from "./VaultSection";
import {e4store} from "../lib/e4store";
import E6Settings from "./E6Settings";
/* 离席锁（R7-W1 附录 B 第 383 项）：闲置超时设置 + 立即锁定。仅机主可改超时。 */
function IdleLockSection(){
 const[st,setSt]=React.useState<any>(null);const[err,setErr]=React.useState("");const[msg2,setMsg2]=React.useState("");
 const isOwner=!!loadSession()?.isOwner;
 React.useEffect(()=>{getIdleLockStatus().then(setSt).catch(()=>setErr("读取离席锁设置未成功"))},[]);
 const save=async(v:string)=>{try{const r=await setIdleLockTimeout(Number(v));setSt({...st,...r});setMsg2("已保存")}catch{setMsg2("保存未成功，请稍后重试")}};
 const lock=async()=>{try{await lockNow();setMsg2("已锁定，刷新后见锁屏")}catch{setMsg2("锁定未成功，请稍后重试")}};
 if(!st&&!err)return null;
 return <section id="settings-idle-lock"><h2>离席锁</h2>
 {err?<div className="wb-notice" role="alert">{err}</div>:<>
 <p>离开多久后自动锁屏：{st.enabled?`每 ${st.idle_timeout_seconds} 秒无操作即锁定`:"已关闭（设为 0 即关闭）"}。锁屏后需重新输入密码才能继续。</p>
 {isOwner?<div className="wb-page-actions"><label htmlFor="idle-timeout">闲置超时</label><select id="idle-timeout" value={String(st.idle_timeout_seconds)} onChange={e=>save(e.target.value)}>
  <option value="0">关闭</option><option value="300">5 分钟</option><option value="600">10 分钟</option><option value="900">15 分钟</option><option value="1800">30 分钟</option><option value="3600">60 分钟</option>
 </select><button className="wb-primary-btn" onClick={lock}>立即锁定</button><span role="status">{msg2}</span></div>:<p>仅机主可修改闲置超时。</p>}
 </>}
 </section>}
/* P1-9（Wave 2）：系统设置聚合页——一次打开可见模型 Key、日志、用量、
   账号四项。Key 只显示“是否已配 / 加密姿态”，绝不显示明文；四项均链到
   对应详情页（第三层系统管理，不放首页）。 */
function SettingsOverview(){
 const models=useApi("/v1/models"); const logs=useApi("/v1/settings/logs");
 const usageAgg=useApi("/v1/system/settings"); const me=useApi("/v1/auth/me");
 const usage:any=usageAgg.data?{loading:false,error:usageAgg.error,data:(usageAgg.data as any)?.usage}:usageAgg;
 const m:any=models.data; const l:any=logs.data; const a:any=me.data;
 const def=m&&Array.isArray(m.models)?m.models.find((x:any)=>x.id===m.default_id||x.model===m.default_id||x.name===m.default_id):null;
 const enc=m?.encryption;
 const fmtBytes=(n:number)=>n>=1073741824?(n/1073741824).toFixed(1)+" GB":n>=1048576?(n/1048576).toFixed(0)+" MB":n>=1024?(n/1024).toFixed(0)+" KB":String(n)+" 字节";
 return <section className="wb-settings-overview" aria-label="系统设置总览"><h2>总览</h2><div className="wb-overview-grid">
  <div className="wb-overview-cell"><h3>模型 Key</h3>{models.loading?<p role="status">正在加载…</p>:models.error?<p className="wb-notice" role="alert">{models.error}</p>:<><p>已配置 {m?.count??0} 个模型{def?`（默认：${def.display_name||def.model||def.name}）`:""}</p><p>密钥存储：{enc?(enc.protection||enc.source||"未知"):"未知"}（Key 不在此显示明文）</p></>}<p><a href="#/p/ModelManager">去模型管理</a></p></div>
  <div className="wb-overview-cell"><h3>日志</h3>{logs.loading?<p role="status">正在加载…</p>:logs.error?<p className="wb-notice" role="alert">{logs.error}</p>:<><p>保留 {l?.retention_days??"—"} 天，上限 {typeof l?.max_total_bytes==="number"?fmtBytes(l.max_total_bytes):"—"}</p><p>当前日志 {typeof l?.total_bytes==="number"?fmtBytes(l.total_bytes):"—"}</p></>}<p><a href="#/p/SystemDiagnostics">去系统状态</a></p></div>
  <div className="wb-overview-cell"><h3>用量</h3>{usage.loading?<p role="status">正在加载…</p>:usage.error?<p className="wb-notice" role="alert">{usage.error}</p>:<DataView data={usage.data}/>}<p><a href="#/p/usage">去用量与成本</a></p></div>
  <div className="wb-overview-cell"><h3>账号</h3>{me.loading?<p role="status">正在加载…</p>:me.error?<p className="wb-notice" role="alert">{me.error}</p>:<><p>{a?.display_name||a?.principal||"—"}{a?.principal&&a?.display_name?`（${a.principal}）`:""}</p><p>{a?.is_owner?"机主账号":a?.is_root?"根账号":"成员账号"}</p></>}</div>
 </div></section>}
/* E12（Wave 3，E4 打磨点 397“语言切换”）：语言开关 —— 与叠加层
   jarvis-i18n.js 共用 localStorage 键 jarvis.lang.v1；优先调叠加层的
   __jarvisSetLang（同一键 + 刷新），叠加层未加载时直接写键 + 刷新兜底。
   默认中文（Wave 2 P1-6）；英文模式由叠加层逐节点翻译，品牌名只留 Jarvis。 */
function LanguageSection(){
 const [lang,setLangState]=React.useState(()=>{try{return localStorage.getItem("jarvis.lang.v1")||"zh"}catch{return "zh"}});
 const [msg3,setMsg3]=React.useState("");
 const setLang=(next:string)=>{try{
   const fn=(window as any).__jarvisSetLang;
   if(typeof fn==="function"){fn(next);return}
   localStorage.setItem("jarvis.lang.v1",next);location.reload();
  }catch{setMsg3("语言切换未成功，请稍后重试")}setLangState(next)};
 return <section id="settings-language" aria-label="语言"><h2>语言</h2>
 <p>界面语言：中文或英文。英文模式由语言叠加层翻译（品牌名只留 Jarvis）。</p>
 <div className="wb-page-actions" role="group" aria-label="选择语言">
  <button type="button" className="wb-primary-btn" aria-pressed={lang==="zh"} disabled={lang==="zh"} onClick={()=>setLang("zh")}>中文</button>
  <button type="button" className="wb-primary-btn" aria-pressed={lang==="en"} disabled={lang==="en"} onClick={()=>setLang("en")}>English</button>
  <span role="status">{msg3}</span></div></section>}
/* 跨设备同步（V3 提前线 D 分片 B）：状态/对端/冲突真显示，单通道
   /v1/sync/*（lib/api），不加一级入口。合并权威 pycrdt CRDT，
   冲突在此留痕可见，不静默覆盖。 */
function SyncSection(){
 const s=useApi("/v1/sync/status"); const [msg,setMsg]=React.useState("");
 const d:any=s.data;
 const toggle=async()=>{try{await api("/v1/sync/enable",{method:"POST",body:JSON.stringify({enabled:!d?.enabled})});setMsg(d?.enabled?"多端同步已关闭":"多端同步已开启");location.reload()}catch{setMsg("同步开关未成功，请稍后重试")}};
 const run=async(peer:string)=>{try{const r:any=await api("/v1/sync/run",{method:"POST",body:JSON.stringify({peer})});setMsg(`与「${peer}」同步完成：拉取应用 ${r?.pull_report?.applied??0} 项、冲突 ${r?.pull_report?.conflict_count??0} 项`)}catch{setMsg(`与「${peer}」同步未成功，请确认对端已开机且地址正确`)}};
 return <section id="settings-sync" aria-label="跨设备同步"><h2>跨设备同步</h2>
 {s.loading?<div className="wb-empty" role="status">正在加载…</div>:s.error?<div className="wb-notice" role="alert">{s.error}</div>:<>
 <p>状态：{d?.enabled?"已开启":"已关闭（默认关）"}；本机节点 {d?.node_id||"—"}；合并引擎 {d?.merge_engine||"—"}；已跟踪实体 {d?.tracked_entities??0} 个；已签发配对令牌 {d?.pairing_tokens_issued??0} 个。</p>
 <p>离线队列：{d?.offline_queue?`排队中 ${d.offline_queue.queued_total??0} 个任务（待执行 ${d.offline_queue.pending??0}、待分配 ${d.offline_queue.pending_assignment??0}），执行中 ${d.offline_queue.running??0} 个；断网关机不丢，同步到另一台可续跑。`:"暂时读不到任务台账。"}</p>
 {Array.isArray(d?.peers)&&d.peers.length>0?<table className="wb-table"><thead><tr><th>设备</th><th>地址</th><th>上次同步</th><th>操作</th></tr></thead><tbody>{d.peers.map((p:any,i:number)=><tr key={i}><td>{p.name||"未命名设备"}</td><td>{p.base_url||"—"}</td><td>{p.last_sync_at||"从未"}</td><td><button className="wb-primary-btn" disabled={!d?.enabled} onClick={()=>run(p.name)}>立即同步</button></td></tr>)}</tbody></table>:<p>暂无已配对设备。</p>}
 {Array.isArray(d?.recent_conflicts)&&d.recent_conflicts.length>0?<><h3>最近同步冲突（已按 CRDT 收敛并留痕）</h3><ul>{d.recent_conflicts.map((c:any,i:number)=><li key={i}>{c.at||""} {c.kind||""}/{c.id||""}：{c.reason||""}</li>)}</ul></>:<p>暂无同步冲突。</p>}
 <div className="wb-page-actions"><button className="wb-primary-btn" onClick={toggle}>{d?.enabled?"关闭多端同步":"开启多端同步"}</button><span role="status">{msg}</span></div>
 </>}</section>}
export default function Settings(){
 const aggUsage=useApi("/v1/system/settings");
 const s=useApi("/v1/a2a/settings"); const wake=useApi("/v1/voice/wake/status"); const voice=useApi("/v1/voice/settings");
 const up=useApi("/v1/upgrade/status"); const research=useApi("/v1/network/research"); const [msg,setMsg]=React.useState("");
 /* Wave 2（422 修）：唤醒监听先读状态再发 {enabled}——后端 WakeListeningBody
    要求 enabled 字段，旧按钮发 {} 得 422；检查唤醒要传录音文件（后端要求
    File 上传），旧按钮发 {} 得 422，改为文件框 + FormData。 */
 const [listeningOn,setListeningOn]=React.useState<boolean|null>(null);
 React.useEffect(()=>{if(wake.data&&typeof (wake.data as any).listening_enabled==="boolean")setListeningOn((wake.data as any).listening_enabled)},[wake.data]);
 const toggleListening=async()=>{const next=!(listeningOn??false);try{await api("/v1/voice/wake/listening",{method:"POST",body:JSON.stringify({enabled:next})});setListeningOn(next);setMsg(next?"常驻监听已开启":"常驻监听已关闭")}catch{setMsg("监听开关未成功，请稍后重试")}};
 const wakeFileRef=React.useRef<HTMLInputElement|null>(null);
 const checkWake=async()=>{const f=wakeFileRef.current?.files?.[0];if(!f){setMsg("检查唤醒：请先选一段录音（说几遍“贾维斯”）。");return}const fd=new FormData();fd.append("file",f);try{const r=await authFetch("/v1/voice/wake/check",{method:"POST",credentials:"include",headers:authHeaders(),body:fd});if(!r.ok)throw new Error("请求未成功（"+r.status+"）");const j=await r.json();setMsg("检查结果："+(typeof j==="string"?j:JSON.stringify(j)))}catch{setMsg("检查唤醒未成功，请稍后重试")}};
 const post=async(label:string,path:string)=>{try{await api(path,{method:"POST",body:"{}"});setMsg(label+"已提交")}catch{setMsg(label+"未成功，请稍后重试")}};
 const setResearch=async(enabled:boolean)=>{try{await api("/v1/network/research",{method:"PUT",body:JSON.stringify({enabled})});setMsg(enabled?"联网检索已开启":"联网检索已关闭")}catch{setMsg("联网检索未成功，请稍后重试")}};
 return <section className="wb-page wb-page-settings" data-page="Settings"><h1>系统设置</h1>
 <LanguageSection/><E6Settings/>
 <SettingsOverview/>
 <States loading={s.loading} error={s.error} empty={false}/><DataView data={s.data}/>
 <h2>语音对话</h2><DataView data={voice.data}/>
 <div id="settings-wake-word"><h2>语音唤醒</h2>
 {wake.loading?<div className="wb-empty" role="status">正在加载…</div>:wake.error?<div className="wb-notice" role="alert">{wake.error}</div>:<DataView data={wake.data}/>}
 <div className="wb-page-actions"><button className="wb-primary-btn" onClick={toggleListening}>{listeningOn?"停止监听":"开始监听"}</button>
 <label className="wb-act-field">录音文件<input ref={wakeFileRef} type="file" accept="audio/*,.wav,.mp3,.m4a,.ogg"/></label>
 <button className="wb-primary-btn" onClick={checkWake}>检查唤醒状态</button>
 <button className="wb-primary-btn" onClick={()=>post("下载唤醒词模型","/v1/voice/wake/kws-model/download")}>下载唤醒词模型</button><span role="status">{msg}</span></div></div>
 <VaultSection/>
 <section id="settings-display"><h2>显示与护眼（仅本机）</h2><p className="a3-sub">以下三项只保存在本机浏览器，换设备即恢复默认；改完立即生效（字号/夜间变暗作用于全站）。</p>
 <div className="a3-row"><label>字体大小<select aria-label="字体大小" value={e4store.fontSize} onChange={e=>{e4store.setFontSize(e.target.value);dispatchEvent(new Event("jarvis:e4prefs"));setMsg("字体已改："+e.target.value+"。")}}><option>标准</option><option>大</option><option>特大</option></select></label></div>
 <div className="a3-row"><label>夜间模式定时<input type="checkbox" aria-label="启用夜间模式定时" checked={e4store.nightSchedule.enabled} onChange={e=>{const v={...e4store.nightSchedule,enabled:e.target.checked};e4store.setNightSchedule(v);dispatchEvent(new Event("jarvis:e4prefs"));setMsg(v.enabled?"夜间模式定时已开（到点自动变暗）。":"夜间模式定时已关。")}}/> 启用夜间模式定时</label><label>开始<input type="time" aria-label="夜间开始" value={e4store.nightSchedule.start} onChange={e=>{const v={...e4store.nightSchedule,start:e.target.value};e4store.setNightSchedule(v);dispatchEvent(new Event("jarvis:e4prefs"))}}/> </label><label>结束<input type="time" aria-label="夜间结束" value={e4store.nightSchedule.end} onChange={e=>{const v={...e4store.nightSchedule,end:e.target.value};e4store.setNightSchedule(v);dispatchEvent(new Event("jarvis:e4prefs"))}}/> </label></div>
 <p className="a3-sub">夜间模式是定时变暗（亮度滤镜），不是第二套深色主题——P1-1 单浅色主题不变。</p>
 <div className="a3-row"><label><input type="checkbox" aria-label="敏感信息打码" checked={e4store.maskSecrets} onChange={e=>{e4store.setMaskSecrets(e.target.checked);setMsg(e.target.checked?"敏感信息打码已开：聊天里显示的 Key/手机号/卡号会被打码（仅显示层，原文不动）。":"敏感信息打码已关。")}}/> 敏感信息打码</label></div>
 <p className="a3-sub">打码只作用于显示层：API Key（sk-…）、手机号、银行卡号在聊天记录里显示为掩码，原始消息文本与发送内容不动。</p></section>
 <SyncSection/>
 <IdleLockSection/>
 <section id="settings-models"><h2>模型与 Key</h2><p>在本页的模型管理中填写与更换密钥。</p></section>
 <section id="settings-usage"><h2>用量</h2><DataView data={(aggUsage.data as any)?.usage}/></section>
 <section id="settings-research"><h2>联网检索</h2><p>开关关闭后立即生效，无需重启。开启前请先看下面的出站说明（由后端实时返回，与登记表同源）；完整出站清单见“关于与隐私”页。环境变量强制覆盖时，以环境变量为准，界面开关改了也不生效。</p>
 {research.loading?<div className="wb-empty" role="status">正在加载…</div>:research.error?<div className="wb-notice" role="alert">{research.error}</div>:<DataView data={research.data}/>}
 <div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>setResearch(true)}>开启联网检索</button>
 <button className="wb-primary-btn" onClick={()=>setResearch(false)}>关闭联网检索</button><span role="status">{msg}</span></div></section>
 <h2>检查更新</h2><DataView data={up.data}/><div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>post("检查更新","/v1/upgrade/check")}>检查更新</button>
 <button className="wb-primary-btn" onClick={()=>post("保存设置","/v1/a2a/settings")}>保存设置</button><span role="status">{msg}</span></div>
 <h2>局域网与远程访问</h2><DataView data={useApi("/v1/lan-access/status").data}/><DataView data={useApi("/v1/remote-access/status").data}/>
 <h2>时区</h2><TimezoneForm/>
 </section>}
