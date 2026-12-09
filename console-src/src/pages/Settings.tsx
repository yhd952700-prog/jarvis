import React from "react";
import {useApi,api} from "../lib/api";
import {getIdleLockStatus,loadSession,lockNow,setIdleLockTimeout} from "../auth";
import {States,DataView} from "../lib/ui";
import {TimezoneForm} from "./TimezoneForm";
import {VaultSection} from "./VaultSection";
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
export default function Settings(){
 const s=useApi("/v1/a2a/settings"); const wake=useApi("/v1/voice/wake/status"); const voice=useApi("/v1/voice/settings");
 const up=useApi("/v1/upgrade/status"); const research=useApi("/v1/network/research"); const [msg,setMsg]=React.useState("");
 const post=async(label:string,path:string)=>{try{await api(path,{method:"POST",body:"{}"});setMsg(label+"已提交")}catch{setMsg(label+"未成功，请稍后重试")}};
 const setResearch=async(enabled:boolean)=>{try{await api("/v1/network/research",{method:"PUT",body:JSON.stringify({enabled})});setMsg(enabled?"联网检索已开启":"联网检索已关闭")}catch{setMsg("联网检索未成功，请稍后重试")}};
 return <section className="wb-page wb-page-settings" data-page="Settings"><h1>系统设置</h1>
 <States loading={s.loading} error={s.error} empty={false}/><DataView data={s.data}/>
 <h2>语音对话</h2><DataView data={voice.data}/>
 <div id="settings-wake-word"><h2>语音唤醒</h2>
 {wake.loading?<div className="wb-empty" role="status">正在加载…</div>:wake.error?<div className="wb-notice" role="alert">{wake.error}</div>:<DataView data={wake.data}/>}
 <div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>post("开始监听","/v1/voice/wake/listening")}>开始 / 停止监听</button>
 <button className="wb-primary-btn" onClick={()=>post("检查唤醒","/v1/voice/wake/check")}>检查唤醒状态</button>
 <button className="wb-primary-btn" onClick={()=>post("下载唤醒词模型","/v1/voice/wake/kws-model/download")}>下载唤醒词模型</button></div></div>
 <VaultSection/>
 <IdleLockSection/>
 <section id="settings-models"><h2>模型与 Key</h2><p>在本页的模型管理中填写与更换密钥。</p></section>
 <section id="settings-usage"><h2>用量</h2><DataView data={useApi("/v1/a2a/usage/caps").data}/></section>
 <section id="settings-research"><h2>联网检索</h2><p>开关关闭后立即生效，无需重启。开启前请先看下面的出站说明（由后端实时返回，与登记表同源）；完整出站清单见“关于与隐私”页。环境变量强制覆盖时，以环境变量为准，界面开关改了也不生效。</p>
 {research.loading?<div className="wb-empty" role="status">正在加载…</div>:research.error?<div className="wb-notice" role="alert">{research.error}</div>:<DataView data={research.data}/>}
 <div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>setResearch(true)}>开启联网检索</button>
 <button className="wb-primary-btn" onClick={()=>setResearch(false)}>关闭联网检索</button><span role="status">{msg}</span></div></section>
 <h2>检查更新</h2><DataView data={up.data}/><div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>post("检查更新","/v1/upgrade/check")}>检查更新</button>
 <button className="wb-primary-btn" onClick={()=>post("保存设置","/v1/a2a/settings")}>保存设置</button><span role="status">{msg}</span></div>
 <h2>局域网与远程访问</h2><DataView data={useApi("/v1/lan-access/status").data}/><DataView data={useApi("/v1/remote-access/status").data}/>
 <h2>时区</h2><TimezoneForm/>
 </section>}
