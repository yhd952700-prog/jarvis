import React, {useState} from "react";
import {api,useApi} from "../lib/api";
import {authHeaders,authFetch} from "../auth";
import {States,DataView,Actions,Skeleton} from "../lib/ui";
/* R5 Fix-C (A-13): 用量页补数字——/v1/ops/layer0（今日用量 today_tokens）
   与 /v1/ops/unit-cost（每个助手的成本），经 Extra + DataView 展示。 */
const GET=['/v1/a3m/me/export','/v1/ops/layer0','/v1/ops/unit-cost']; const ACTS:[string,string,string][]=[['导出我的数据', 'POST', '/v1/accounts/export/all'], ['查看我的用量规则', 'GET', '/v1/a3m/me/usage-policy']];
/* E11（Wave 3）：删除我的全部数据——POST /v1/accounts/delete-my-data。
   两步确认：先 dry_run 预览会删掉什么，再显式确认执行；不可逆。
   保留项（后端如实告知）：工作区文件、用量账本、审计事件不删。 */
function DeleteMyData(){const [open,setOpen]=React.useState(false);const [preview,setPreview]=React.useState<any>(null);const [msg,setMsg]=React.useState("");const [busy,setBusy]=React.useState("");const [done,setDone]=React.useState(false);
 async function showPreview(){setBusy("preview");setMsg("");try{const d:any=await api("/v1/accounts/delete-my-data",{method:"POST",body:JSON.stringify({confirm:true,dry_run:true})});setPreview(d);setOpen(true)}catch{setMsg("预览未成功，请稍后重试")}finally{setBusy("")}}
 async function confirmDelete(){setBusy("delete");setMsg("");try{const d:any=await api("/v1/accounts/delete-my-data",{method:"POST",body:JSON.stringify({confirm:true,dry_run:false})});setDone(true);setPreview(d);setMsg("已删除。工作区文件、用量账本与审计事件按说明保留。")}catch(e:any){setMsg(e?.message||"删除未成功，请稍后重试")}finally{setBusy("")}}
 if(done)return <section aria-label="删除我的数据"><h2>删除我的数据</h2><p role="status">{msg}</p></section>;
 return <section aria-label="删除我的数据"><h2>删除我的数据</h2>
 <p>删除本账号的全部个人数据：对话、记忆（含决定规则）、知识文档、员工、目标。不可逆，请先预览再确认。工作区文件、用量账本与审计事件不删除。</p>
 <div className="wb-page-actions"><button type="button" className="wb-quiet-btn" disabled={busy==="preview"} onClick={showPreview}>预览删除范围</button><span role="status">{msg}</span></div>
 {open&&preview&&<div className="wb-dialog" role="dialog" aria-label="确认删除我的数据"><h3>这次删除会包含</h3><DataView data={preview}/><p>确认后立即执行，不可恢复。</p><button type="button" className="wb-primary-btn" disabled={busy==="delete"} onClick={confirmDelete}>确认删除我的数据</button><button type="button" className="wb-icon-btn" onClick={()=>setOpen(false)}>取消</button></div>}
 </section>}
export default function MyData(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-mydata" data-page="MyData"><h1>我的数据</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/><DeleteMyData/><ExportSection/></section>}
function Extra({path}:{path:string}){const q=useApi(path);const title=path==="/v1/ops/layer0"?"用量":path==="/v1/ops/unit-cost"?"每个助手的成本":"";if(q.loading)return <Skeleton/>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <div>{title?<h2>{title}</h2>:null}<DataView data={q.data}/></div>}
function ExportSection(){
 const[chatSess,setChatSess]=useState("");const[msg,setMsg]=useState("");const[busy,setBusy]=useState(false);
 async function exportAll(){setBusy(true);setMsg("");try{const r=await authFetch("/v1/accounts/export/all",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({include_files:false})});if(!r.ok)throw new Error("导出未成功（"+r.status+"）");const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="jarvis-my-data.zip";a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);setMsg("已导出我的数据归档（ZIP 已下载；范围与排除原因见包内 manifest）。")}catch(e:any){setMsg(e.message||"导出未成功")}finally{setBusy(false)}}
 async function exportChat(){setBusy(true);setMsg("");try{const d:any=await api("/v1/chat/export",{method:"POST",body:JSON.stringify({session_id:chatSess||undefined,format:"json"})});const n=(d.sessions||[]).length;setMsg("已导出聊天记录："+n+" 个会话。")}catch(e:any){setMsg(e.message||"导出未成功")}finally{setBusy(false)}}
 return <>
 <h2>数据导出（392）</h2>
 <p className="a3-sub">导出我的数据人可读归档为 ZIP（范围与排除原因见包内 manifest），或导出聊天记录为 JSON。跨机迁移核心数据请用 JARVIS 核心数据迁移包（Core Data Migration Package）。旧 Actions 里的「导出我的数据」曾标为 GET，实际后端是 POST，这里已按 POST 接线。</p>
 <div className="wb-page-actions"><button type="button" className="wb-primary-btn" disabled={busy} onClick={exportAll}>{busy?"导出中…":"导出我的数据归档（ZIP）"}</button></div>
 <div className="a3-row"><label>会话 ID（留空导出全部会话）<input aria-label="导出会话 ID" value={chatSess} onChange={e=>setChatSess(e.target.value)} placeholder="如 workbench-<bot_id>"/></label><button type="button" className="wb-primary-btn" disabled={busy} onClick={exportChat}>导出聊天记录</button></div>
 {msg&&<p role="status">{msg}</p>}
 </>}

