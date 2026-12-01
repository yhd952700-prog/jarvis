import React from "react";
import {useApi,api} from "../lib/api";
import {States,DataView} from "../lib/ui";
// R1 回补：以下清单逐项对 src/gateway/account_backup.py 的收集口径
// （identity/credentials/_collect_files/_collect_employees/_collect_goals/
//  _collect_knowledge/_collect_workbench/_collect_knowledge_enterprise/_collect_stores）。
export const EXPORT_SCOPE_INCLUDED = [
 "账号与成员（账号树、身份信息）",
 "登录凭据记录（加密保存，不是明文密码）",
 "模型配置（只含服务商与模型名等信息，不含任何密钥）",
 "工作区文件与产物",
 "我的员工",
 "目标",
 "知识库文档与检索索引",
 "工作台分组与 Bot（含群聊、日常安排与头像）",
 "企业知识文档（含分类、历史版本与原文文件）",
 "长期记忆与记忆修订",
 "个人记忆、对话记录与个人资料（偏好、事实、名单、关系）",
];
export const EXPORT_SCOPE_EXCLUDED = [
 "模型密钥与口令保险箱（换机后请到「系统设置 → 模型与 Key」重新填写）",
 "登录令牌（只在本机有效，导出不会让它在其他设备上生效）",
];
export default function Backup(){
 const status=useApi("/v1/a2a/backup/status"); const list=useApi("/v1/a2a/backup/list");
 const [open,setOpen]=React.useState(false); const [msg,setMsg]=React.useState("");
 const [pass,setPass]=React.useState(""); const [passErr,setPassErr]=React.useState("");
 const run=async()=>{if(pass.length<8){setPassErr("备份口令至少 8 位");return;}setPassErr("");try{await api("/v1/accounts/backup/export",{method:"POST",body:JSON.stringify({scope:"all",passphrase:pass})});setMsg("导出已开始");setPass("")}catch{setMsg("导出未成功，请稍后重试")}setOpen(false)};
 return <section className="wb-page wb-page-backup" data-page="Backup"><h1>备份与恢复</h1>
 <States loading={status.loading} error={status.error} empty={false}/><DataView data={status.data}/><DataView data={list.data}/>
 <div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>setOpen(true)}>导出账号备份</button>
 <button className="wb-primary-btn" onClick={async()=>{try{await api("/v1/a2a/backup/run-now",{method:"POST",body:"{}"});setMsg("备份已开始")}catch{setMsg("备份未成功，请稍后重试")}}}>立即备份</button>
 <button className="wb-primary-btn" onClick={async()=>{try{await api("/v1/a2a/backup/restore-latest",{method:"POST",body:"{}"});setMsg("恢复已开始")}catch{setMsg("恢复未成功，请稍后重试")}}}>恢复最近备份</button><span role="status">{msg}</span></div>
 {open&&<div className="wb-dialog" role="dialog" aria-label="确认导出范围"><h2>这次导出会包含</h2><ul>{EXPORT_SCOPE_INCLUDED.map(x=><li key={x}>{x}</li>)}</ul><h3>不会包含</h3><ul>{EXPORT_SCOPE_EXCLUDED.map(x=><li key={x}>{x}</li>)}</ul><label>备份口令<input type="password" value={pass} onChange={e=>setPass(e.target.value)} autoComplete="new-password" placeholder="至少 8 位" /></label>{passErr&&<p role="alert">{passErr}</p>}<p>导出包用此口令加密；导入时需要同一口令，请牢记。</p><button className="wb-primary-btn" onClick={run}>确认导出</button><button className="wb-icon-btn" onClick={()=>setOpen(false)}>取消</button></div>}
 </section>}
