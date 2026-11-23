import React from "react";
import {useApi,api} from "../lib/api";
import {States,DataView} from "../lib/ui";
export default function Knowledge(){
 const st=useApi("/v1/knowledge/status"); const docs=useApi("/v1/knowledge/documents"); const ent=useApi("/v1/knowledge/enterprise");
 const [q,setQ]=React.useState(""); const [res,setRes]=React.useState<unknown>(null); const [msg,setMsg]=React.useState("");
 return <section className="wb-page wb-page-knowledge" data-page="Knowledge"><h1>知识中心</h1>
 <States loading={st.loading} error={st.error} empty={false}/><DataView data={st.data}/><DataView data={docs.data}/>
 <div className="wb-page-actions"><input aria-label="搜索知识" value={q} onChange={e=>setQ(e.target.value)}/><button className="wb-primary-btn" onClick={async()=>{try{setRes(await api("/v1/knowledge/search?q="+encodeURIComponent(q)))}catch{setMsg("搜索未成功，请稍后重试")}}}>搜索</button>
 <button className="wb-primary-btn" onClick={async()=>{try{await api("/v1/knowledge/maintenance/reindex",{method:"POST",body:"{}"});setMsg("重建索引已开始")}catch{setMsg("重建索引未成功")}}}>重建索引</button><span role="status">{msg}</span></div>
 <DataView data={res}/>
 <div className="wb-page-enterprise" data-block="knowledgeEnterprise"><h2>企业知识</h2>
 {ent.loading?<div className="wb-empty" role="status">正在加载…</div>:ent.error?<div className="wb-notice" role="alert">{ent.error}</div>:<DataView data={ent.data}/>}</div>
 </section>}
