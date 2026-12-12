import React from "react";
import {useApi} from "../lib/api";
import {authHeaders,authFetch} from "../auth";
import {States,DataView,Actions} from "../lib/ui";
/* E4 子批 2：372 电脑文件浏览（GET /v1/files?path=，面包屑 + 进目录 +
   下载）与 373 文件直传（POST /v1/files/upload，multipart file + path）。
   原页只 dump 全库 JSON，本次改为可用的浏览面。 */
const ACTS:[string,string,string][]=[['全库搜索', 'GET', '/v1/files/search-all']];
export default function Files(){
 const[path,setPath]=React.useState("");
 const q=useApi(`/v1/files?path=${encodeURIComponent(path)}`);
 const[file,setFile]=React.useState<File|null>(null);const[msg,setMsg]=React.useState("");const[busy,setBusy]=React.useState(false);
 const entries:any[]=(q.data as any)?.entries||[];
 const crumbs=path?path.split("/").filter(Boolean):[];
 function go(p:string){setPath(p)}
 async function upload(){if(!file)return;setBusy(true);setMsg("");try{const fd=new FormData();fd.append("file",file);fd.append("path",path);const r=await authFetch("/v1/files/upload",{method:"POST",credentials:"include",headers:authHeaders(),body:fd});if(!r.ok)throw new Error("请求未成功（"+r.status+"），请稍后重试");const d=await r.json();setMsg(`已上传：${file.name}（${d.path||path||"根目录"}）。`);setFile(null);location.reload()}catch(e:any){setMsg(e.message||"上传未成功，请稍后重试")}finally{setBusy(false)}}
 return <section className="wb-page wb-page-files" data-page="Files"><h1>文件</h1><p className="a3-sub">本机账号空间内的文件：点目录进入，点文件下载；上传默认落到当前目录。</p>
 <nav className="wb-crumbs" aria-label="路径"><button className="wb-quiet-btn" onClick={()=>go("")}>根目录</button>{crumbs.map((c,i)=><React.Fragment key={i}><span aria-hidden="true"> / </span><button className="wb-quiet-btn" onClick={()=>go(crumbs.slice(0,i+1).join("/"))}>{c}</button></React.Fragment>)}</nav>
 <States loading={q.loading} error={q.error} empty={!q.loading&&!q.error&&entries.length===0}/>
 {entries.length===0&&!q.loading&&!q.error&&<p className="a3-sub">这个目录是空的。</p>}
 {entries.map((e:any)=>{const name=e.name||e.path||"";const isDir=e.type==="dir"||e.is_dir===true||e.kind==="dir";const child=path?path+"/"+name:name;return <div key={name} className="a3-card"><span className="a3-card-title">{isDir?"📁 ":"📄 "}{name}</span><span className="a3-sub">{e.size!=null?`大小 ${e.size}`:""}{e.modified_at||e.mtime?` · ${new Date(typeof (e.modified_at||e.mtime)==="number"?(e.modified_at||e.mtime)*1000:(e.modified_at||e.mtime)).toLocaleString()}`:""}</span><div className="wb-page-actions">{isDir?<button className="wb-primary-btn" onClick={()=>go(child)}>进入</button>:<a className="wb-primary-btn" href={`/v1/files/download?path=${encodeURIComponent(child)}`} target="_blank" rel="noreferrer">下载</a>}</div></div>})}
 <h2>上传到当前目录</h2><p className="a3-sub">当前目录：{path||"根目录"}</p>
 <div className="wb-page-actions"><input type="file" aria-label="选择上传文件" onChange={e=>setFile(e.target.files?.[0]||null)}/><button className="wb-primary-btn" disabled={!file||busy} onClick={upload}>{busy?"上传中…":"上传"}</button><span role="status">{msg}</span></div>
 <Actions items={ACTS}/>
 </section>}
