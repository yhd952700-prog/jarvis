import React from "react";
import {useApi,api} from "../lib/api";
import {States,DataView} from "../lib/ui";
import {TimezoneForm} from "./TimezoneForm";
export default function Settings(){
 const s=useApi("/v1/a2a/settings"); const wake=useApi("/v1/voice/wake/status"); const voice=useApi("/v1/voice/settings");
 const up=useApi("/v1/upgrade/status"); const [msg,setMsg]=React.useState("");
 const post=async(label:string,path:string)=>{try{await api(path,{method:"POST",body:"{}"});setMsg(label+"已提交")}catch{setMsg(label+"未成功，请稍后重试")}};
 return <section className="wb-page wb-page-settings" data-page="Settings"><h1>系统设置</h1>
 <States loading={s.loading} error={s.error} empty={false}/><DataView data={s.data}/>
 <h2>语音对话</h2><DataView data={voice.data}/>
 <div id="settings-wake-word"><h2>语音唤醒</h2>
 {wake.loading?<div className="wb-empty" role="status">正在加载…</div>:wake.error?<div className="wb-notice" role="alert">{wake.error}</div>:<DataView data={wake.data}/>}
 <div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>post("开始监听","/v1/voice/wake/listening")}>开始 / 停止监听</button>
 <button className="wb-primary-btn" onClick={()=>post("检查唤醒","/v1/voice/wake/check")}>检查唤醒状态</button>
 <button className="wb-primary-btn" onClick={()=>post("下载唤醒词模型","/v1/voice/wake/kws-model/download")}>下载唤醒词模型</button></div></div>
 <section id="settings-vault"><h2>Vault（凭据库）</h2><p>访问凭据与密钥保存在本机 Vault（凭据库）中，不上传、不明文存放。模型密钥在模型管理中填写与更换。</p></section>
 <section id="settings-models"><h2>模型与 Key</h2><p>在本页的模型管理中填写与更换密钥。</p></section>
 <section id="settings-usage"><h2>用量</h2><DataView data={useApi("/v1/a2a/usage/caps").data}/></section>
 <h2>检查更新</h2><DataView data={up.data}/><div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>post("检查更新","/v1/upgrade/check")}>检查更新</button>
 <button className="wb-primary-btn" onClick={()=>post("保存设置","/v1/a2a/settings")}>保存设置</button><span role="status">{msg}</span></div>
 <h2>局域网与远程访问</h2><DataView data={useApi("/v1/lan-access/status").data}/><DataView data={useApi("/v1/remote-access/status").data}/>
 <h2>时区</h2><TimezoneForm/>
 </section>}
