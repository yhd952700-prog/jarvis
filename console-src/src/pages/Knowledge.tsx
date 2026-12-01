import React from "react";
import {useApi,api} from "../lib/api";
import {authHeaders} from "../auth";
import {States,DataView,Skeleton} from "../lib/ui";
export default function Knowledge(){
 const st=useApi("/v1/knowledge/status"); const docs=useApi("/v1/knowledge/documents"); const ent=useApi("/v1/knowledge/enterprise");
 const [q,setQ]=React.useState(""); const [res,setRes]=React.useState<unknown>(null); const [msg,setMsg]=React.useState(""); const [file,setFile]=React.useState<File|null>(null);
 return <section className="wb-page wb-page-knowledge" data-page="Knowledge"><h1>知识中心</h1>
 <States loading={st.loading} error={st.error} empty={false}/><DataView data={st.data}/><DataView data={docs.data}/>
 <div className="wb-page-actions"><input aria-label="搜索知识" value={q} onChange={e=>setQ(e.target.value)}/><button className="wb-primary-btn" onClick={async()=>{try{setRes(await api("/v1/knowledge/search",{method:"POST",body:JSON.stringify({query:q})}))}catch{setMsg("搜索未成功，请稍后重试")}}}>搜索</button>
 <button className="wb-primary-btn" onClick={async()=>{try{await api("/v1/knowledge/maintenance/reindex",{method:"POST",body:"{}"});setMsg("重建索引已开始")}catch{setMsg("重建索引未成功")}}}>重建索引</button><span role="status">{msg}</span></div>
 <div className="wb-page-actions"><input type="file" aria-label="选择文件" onChange={e=>setFile(e.target.files?.[0]||null)}/><button className="wb-primary-btn" disabled={!file} onClick={async()=>{if(!file)return;try{const fd=new FormData();fd.append("file",file);const r=await fetch("/v1/knowledge/documents/upload",{method:"POST",credentials:"include",headers:authHeaders(),body:fd});if(!r.ok)throw new Error("请求未成功（"+r.status+"），请稍后重试");const d=await r.json();setRes(d);setMsg("上传成功")}catch{setMsg("上传未成功，请稍后重试")}}}>上传文件</button></div>
 <DataView data={res}/>
 <div className="wb-page-enterprise" data-block="knowledgeEnterprise"><h2>企业知识</h2>
 {ent.loading?<Skeleton/>:ent.error?<div className="wb-notice" role="alert">{ent.error}</div>:<DataView data={ent.data}/>}</div>
 </section>}
