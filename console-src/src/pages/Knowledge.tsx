import React from "react";
import {useApi,api} from "../lib/api";
import {authHeaders,authFetch} from "../auth";
import {States,DataView,Skeleton} from "../lib/ui";
import {e4store} from "../lib/e4store";
/* E4 子批 2：368 知识库上传（已有同步上传；补异步上传 POST
   /v1/knowledge/documents/upload/jobs（202 + job id）+ 本机跟踪的任务
   列表，逐项轮询 GET /v1/knowledge/ingest/jobs/{job_id} 看状态）；
   369 知识更新提醒（GET /v1/knowledge/enterprise/expiring?days=30）。 */
export default function Knowledge(){
 const st=useApi("/v1/knowledge/status"); const docs=useApi("/v1/knowledge/documents"); const ent=useApi("/v1/knowledge/enterprise/status"); const exp=useApi("/v1/knowledge/enterprise/expiring?days=30&limit=100");
 const [q,setQ]=React.useState(""); const [res,setRes]=React.useState<unknown>(null); const [msg,setMsg]=React.useState(""); const [file,setFile]=React.useState<File|null>(null);
 const [jobFile,setJobFile]=React.useState<File|null>(null); const [jobs,setJobs]=React.useState(()=>e4store.ingestJobs());
 async function uploadAsync(){if(!jobFile)return;try{const fd=new FormData();fd.append("file",jobFile);const r=await authFetch("/v1/knowledge/documents/upload/jobs",{method:"POST",credentials:"include",headers:authHeaders(),body:fd});if(r.status!==202&&!r.ok)throw new Error("请求未成功（"+r.status+"），请稍后重试");const d=await r.json();const j={job_id:String(d.job_id||d.id||""),filename:jobFile.name,at:Date.now()};if(!j.job_id){setMsg("异步上传已受理，但未返回任务号。");return}e4store.addIngestJob(j);setJobs(e4store.ingestJobs());setMsg(`异步上传已受理：${jobFile.name}（任务 ${j.job_id}）。`)}catch{setMsg("异步上传未成功，请稍后重试")}}
 const expDocs:any[]=(exp.data as any)?.documents||(exp.data as any)?.items||(Array.isArray(exp.data)?exp.data:[]);
 return <section className="wb-page wb-page-knowledge" data-page="Knowledge"><h1>知识中心</h1>
 <States loading={st.loading} error={st.error} empty={false}/><DataView data={st.data}/><DataView data={docs.data}/>
 <div className="wb-page-actions"><input aria-label="搜索知识" value={q} onChange={e=>setQ(e.target.value)}/><button className="wb-primary-btn" onClick={async()=>{try{setRes(await api("/v1/knowledge/search",{method:"POST",body:JSON.stringify({query:q})}))}catch{setMsg("搜索未成功，请稍后重试")}}}>搜索</button>
 <button className="wb-primary-btn" onClick={async()=>{try{await api("/v1/knowledge/maintenance/reindex",{method:"POST",body:"{}"});setMsg("重建索引已开始")}catch{setMsg("重建索引未成功")}}}>重建索引</button><span role="status">{msg}</span></div>
 <div className="wb-page-actions"><input type="file" aria-label="选择文件" onChange={e=>setFile(e.target.files?.[0]||null)}/><button className="wb-primary-btn" disabled={!file} onClick={async()=>{if(!file)return;try{const fd=new FormData();fd.append("file",file);const r=await authFetch("/v1/knowledge/documents/upload",{method:"POST",credentials:"include",headers:authHeaders(),body:fd});if(!r.ok)throw new Error("请求未成功（"+r.status+"），请稍后重试");const d=await r.json();setRes(d);setMsg("上传成功")}catch{setMsg("上传未成功，请稍后重试")}}}>上传文件</button></div>
 <h2>异步上传任务</h2><p className="a3-sub">大文件走异步上传（202 受理 + 任务号），这里逐项查状态；任务号只保存在本机。</p>
 <div className="wb-page-actions"><input type="file" aria-label="选择异步上传文件" onChange={e=>setJobFile(e.target.files?.[0]||null)}/><button className="wb-primary-btn" disabled={!jobFile} onClick={uploadAsync}>异步上传</button></div>
 {jobs.length===0?<p className="a3-sub">还没有异步上传任务。</p>:jobs.map(j=><IngestJobRow key={j.job_id} job={j}/>)}
 <DataView data={res}/>
 <div className="wb-page-enterprise" data-block="knowledgeEnterprise"><h2>企业知识</h2>
 {ent.loading?<Skeleton/>:ent.error?<div className="wb-notice" role="alert">{ent.error}</div>:<DataView data={ent.data}/>}</div>
 <h2>知识更新提醒</h2><p className="a3-sub">30 天内到期的企业知识文档（GET /v1/knowledge/enterprise/expiring）。</p>
 {exp.loading?<Skeleton/>:exp.error?<div className="wb-notice" role="alert">{exp.error}</div>:expDocs.length===0?<p className="a3-sub">30 天内没有到期的企业知识文档。</p>:expDocs.map((d:any,i:number)=><div key={d.doc_id||d.id||i} className="a3-card"><span className="a3-card-title">{d.title||d.doc_id||d.id||"文档"}</span><span className="a3-sub">{d.expires_at?`到期 ${new Date(typeof d.expires_at==="number"?d.expires_at*1000:d.expires_at).toLocaleDateString()}`:""}{d.days_left!=null?` · 还剩 ${d.days_left} 天`:""}{d.owner?` · ${d.owner}`:""}</span></div>)}
 </section>}
function IngestJobRow({job}:{job:{job_id:string;filename:string;at:number}}){
 const[st,setSt]=React.useState<any|null>(null);const[err,setErr]=React.useState("");
 React.useEffect(()=>{let on=true;api(`/v1/knowledge/ingest/jobs/${encodeURIComponent(job.job_id)}`).then((d:any)=>{if(on)setSt(d)}).catch((e:any)=>{if(on)setErr(String(e.message||e))});return()=>{on=false}},[job.job_id]);
 const status=st?.status||st?.state||"";const done=status==="done"||status==="completed"||status==="succeeded";
 return <div className="a3-card"><span className="a3-card-title">{job.filename}</span><span className="a3-sub">任务 {job.job_id} · {new Date(job.at).toLocaleString()}</span>{err?<span className="a3-sub">状态未读到：{err}</span>:st?<span className="a3-sub">状态：{status||"—"}{st.total_pages!=null?` · 共 ${st.total_pages} 页`:""}{st.extracted_pages!=null?` · 已提 ${st.extracted_pages} 页`:""}{done?" · 已完成":""}{st.error?` · ${st.error}`:""}</span>:<span className="a3-sub">状态加载中…</span>}<button className="wb-quiet-btn" onClick={()=>{api(`/v1/knowledge/ingest/jobs/${encodeURIComponent(job.job_id)}`).then((d:any)=>setSt(d)).catch((e:any)=>setErr(String(e.message||e)))}}>刷新状态</button></div>}
