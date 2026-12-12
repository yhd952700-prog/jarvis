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
 "审计链与审计链校验密钥、日志与诊断包、超过单文件 64MB 上限的工作区文件（超限文件逐个列入清单 skipped）",
];
// V1.0 有记录例外（与后端 manifest known_exceptions 同清单）：13 类 store
// 整类不随 JARVIS 核心数据迁移包迁移，逐类归属过滤审计 V2.0 前补齐。
export const EXPORT_SCOPE_V1_EXCEPTIONS = [
 "任务台账","工作流定义与运行","审计链","用量账本","技能库与绑定","纠正规矩",
 "组织","项目","日历","渠道","审批","预算","Key 限额",
];
export const EXPORT_SCOPE_TABLE_OMISSIONS = [
 "账号记忆隔离归档表 account_memory_quarantine","账号记忆已学规则表 account_memory_decisions",
 "会话元数据表","会话摘要表","会话标题表","共享话题表","共享话题消息表",
 "待确认推断事实表 profile_pending_facts",
];
export const CORE_PACKAGE_DISCLOSURE =
 "这是 JARVIS 核心数据迁移包（Core Data Migration Package），只迁移清单列明的核心数据，不是整机数据的全部。"+
 "V1.0 有记录例外：以下 13 类整类不随包迁移——"+EXPORT_SCOPE_V1_EXCEPTIONS.join("、")+
 "；以下表级漏项同样不随包——"+EXPORT_SCOPE_TABLE_OMISSIONS.join("、")+
 "。逐类归属过滤审计将在 V2.0 前补齐；迁移后请保留源机数据，确认无误再处置源机。";
export default function Backup(){
 const status=useApi("/v1/a2a/backup/status"); const list=useApi("/v1/a2a/backup/list");
 const [open,setOpen]=React.useState(false); const [msg,setMsg]=React.useState("");
 const [pass,setPass]=React.useState(""); const [passErr,setPassErr]=React.useState("");
 const run=async()=>{if(pass.length<8){setPassErr("迁移包口令至少 8 位");return;}setPassErr("");try{await api("/v1/accounts/backup/export",{method:"POST",body:JSON.stringify({scope:"all",passphrase:pass})});setMsg("导出已开始");setPass("")}catch{setMsg("导出未成功，请稍后重试")}setOpen(false)};
 return <section className="wb-page wb-page-backup" data-page="Backup"><h1>备份与恢复</h1>
 <States loading={status.loading} error={status.error} empty={false}/><DataView data={status.data}/><DataView data={list.data}/>
 <div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>setOpen(true)}>导出 JARVIS 核心数据迁移包</button>
 <button className="wb-primary-btn" onClick={async()=>{try{await api("/v1/a2a/backup/run-now",{method:"POST",body:"{}"});setMsg("备份已开始")}catch{setMsg("备份未成功，请稍后重试")}}}>立即备份</button>
 <button className="wb-primary-btn" onClick={async()=>{try{await api("/v1/a2a/backup/restore-latest",{method:"POST",body:"{}"});setMsg("恢复已开始")}catch{setMsg("恢复未成功，请稍后重试")}}}>恢复最近备份</button><span role="status">{msg}</span></div>
 {open&&<div className="wb-dialog" role="dialog" aria-label="确认导出范围"><h2>JARVIS 核心数据迁移包（Core Data Migration Package）</h2><p>{CORE_PACKAGE_DISCLOSURE}</p><h3>这次导出会包含</h3><ul>{EXPORT_SCOPE_INCLUDED.map(x=><li key={x}>{x}</li>)}</ul><h3>不会包含</h3><ul>{EXPORT_SCOPE_EXCLUDED.map(x=><li key={x}>{x}</li>)}</ul><label>迁移包口令<input type="password" value={pass} onChange={e=>setPass(e.target.value)} autoComplete="new-password" placeholder="至少 8 位" /></label>{passErr&&<p role="alert">{passErr}</p>}<p>迁移包用此口令加密；导入时需要同一口令，请牢记。包内 manifest 真实列出包含类别、排除类别与原因、数据归属、授权范围与版本兼容性。</p><button className="wb-primary-btn" onClick={run}>确认导出</button><button className="wb-icon-btn" onClick={()=>setOpen(false)}>取消</button></div>}
 </section>}
