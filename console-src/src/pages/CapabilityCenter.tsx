import React, {useRef,useState} from "react";
import {useApi} from "../lib/api";
import {authHeaders,authFetch} from "../auth";
import {States,DataView,EmptyState} from "../lib/ui";
/* G5 (A10) 共享技能库视图：取代旧的 DataView 泛型 dump。
   技能是全局的——一个库、全 Bot 共用（后端 SkillStore 单一全局库，
   绑定才是按 Bot 的 jarvis_skill_bindings.json）；本页如实标出这一点。
   数据面：GET /v1/skills（卡片：名/描述/版本/已绑 Bot/启用态）、
   GET /v1/skills/library/usage（用量：运行时审计日志聚合的 runs_started，
   无审计记录的技能用量为 0，不编数字）、GET /v1/skills/library/catalog
   （本地目录可装包 + 安装/更新态）。绑定/解绑走既有端点
   POST /v1/skills/{id}/bind 与 DELETE /v1/skills/{id}/bind/{employee}；
   安装走 POST /v1/skills/library/install，导入走 POST /v1/skills/import
   （文件上传），本地安装走 POST /v1/skills/install/local。 */
async function postJson(path:string,body:unknown):Promise<any>{const r=await authFetch(path,{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify(body)});if(!r.ok){let detail="";try{const j=await r.json();detail=j?.detail||""}catch{}throw new Error(detail||`请求未成功（${r.status}），请稍后重试`)}const t=await r.text();try{return JSON.parse(t)}catch{return t}}
async function deleteJson(path:string):Promise<any>{const r=await authFetch(path,{method:"DELETE",credentials:"include",headers:authHeaders()});if(!r.ok){let detail="";try{const j=await r.json();detail=j?.detail||""}catch{}throw new Error(detail||`请求未成功（${r.status}），请稍后重试`)}const t=await r.text();try{return JSON.parse(t)}catch{return t}}
const EXTRA_GET=['/v1/plugins', '/v1/mcp/servers', '/v1/models'];
export default function CapabilityCenter(){
 const list=useApi('/v1/skills');const usage=useApi('/v1/skills/library/usage');const catalog=useApi('/v1/skills/library/catalog');
 const[bindName,setBindName]=useState<Record<string,string>>({});const[localPath,setLocalPath]=useState("");const[busy,setBusy]=useState("");const[msg,setMsg]=useState("");
 /* E4 366：技能详情（列表行 + /v1/skills/{id}/audit + /v1/skills/{id}/files；无 GET 详情端点，详情由列表行拼装） */
 const[detail,setDetail]=useState<any|null>(null);const[detailAudit,setDetailAudit]=useState<any[]>([]);const[detailFiles,setDetailFiles]=useState<any[]>([]);const[detailBusy,setDetailBusy]=useState(false);
 const fileRef=useRef<HTMLInputElement|null>(null);
 const skills:any[]=(list.data as any)?.skills||[];
 const usageRows:any[]=(usage.data as any)?.skills||[];
 const usageById:Record<string,number>={};usageRows.forEach((u:any)=>{usageById[String(u.skill_id||"")]=Number(u.runs_started||0)});
 const packages:any[]=(catalog.data as any)?.packages||[];
 const total=(list.data as any)?.total??skills.length;const enabled=(list.data as any)?.enabled??0;
 async function openDetail(skill:any){setDetail(skill);setDetailAudit([]);setDetailFiles([]);setDetailBusy(true);try{const a:any=await authFetch(`/v1/skills/${encodeURIComponent(skill.id)}/audit?limit=20`,{credentials:"include",headers:authHeaders()}).then(r=>r.ok?r.json():null).catch(()=>null);const f:any=await authFetch(`/v1/skills/${encodeURIComponent(skill.id)}/files`,{credentials:"include",headers:authHeaders()}).then(r=>r.ok?r.json():null).catch(()=>null);setDetailAudit((a as any)?.rows||(a as any)?.audit||(a as any)?.entries||(Array.isArray(a)?a:[]));setDetailFiles((f as any)?.files||(Array.isArray(f)?f:[]))}catch{}finally{setDetailBusy(false)}}
 /* E4 367：技能开关（POST /v1/skills/{id}/enable|disable） */
 async function toggleSkill(skill:any){const on=!skill.enabled;setBusy("toggle"+skill.id);setMsg("");try{await postJson(`/v1/skills/${encodeURIComponent(skill.id)}/${on?"enable":"disable"}`,{});setMsg(`已${on?"启用":"停用"}：${skill.name||skill.id}。`);location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function bind(skill:any){const employee=(bindName[skill.id]||"").trim();if(!employee){setMsg(`先写要绑定技能「${skill.name||skill.id}」的 Bot（员工）名字。`);return}setBusy("bind"+skill.id);setMsg("");try{await postJson(`/v1/skills/${encodeURIComponent(skill.id)}/bind`,{employee});setMsg(`已把「${skill.name||skill.id}」绑定给 ${employee}。`);location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function unbind(skill:any,employee:string){setBusy("unbind"+skill.id+employee);setMsg("");try{await deleteJson(`/v1/skills/${encodeURIComponent(skill.id)}/bind/${encodeURIComponent(employee)}`);setMsg(`已解绑：${skill.name||skill.id} 不再绑定给 ${employee}。`);location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function install(pkg:any){setBusy("install"+pkg.name);setMsg("");try{const d:any=await postJson("/v1/skills/library/install",{name:pkg.name});setMsg(`已安装：${pkg.name}（${d.action||"installed"}）。装后未启用，首跑仍需审批。`);location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function installLocal(){if(!localPath.trim()){setMsg("先写本机技能包路径（目录 / .zip / .md / .json）。");return}setBusy("install-local");setMsg("");try{await postJson("/v1/skills/install/local",{path:localPath.trim()});setMsg("已本地安装（装后未启用，首跑仍需审批）。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 async function importFile(file:File){setBusy("import");setMsg("");try{const form=new FormData();form.append("file",file);const r=await authFetch("/v1/skills/import",{method:"POST",credentials:"include",headers:authHeaders(),body:form});if(!r.ok){let detail="";try{const j=await r.json();detail=j?.detail||""}catch{}throw new Error(detail||`请求未成功（${r.status}），请稍后重试`)}setMsg(`已导入：${file.name}（装后未启用，首跑仍需审批）。`);location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy("")}}
 return <section className="wb-page wb-page-capabilitycenter" data-page="CapabilityCenter"><h1>能力中心</h1><p className="a3-sub">技能库是全局的：<strong>全 Bot 共用</strong>——同一个技能库，所有 Bot 都能用；「绑定给谁」才是按 Bot 分的。下面每张卡片写明它已绑定给哪些 Bot、被用过多少次。</p>
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&skills.length===0}/>
 {(list.data as any)&&<p className="a3-sub">共 {total} 个技能 · 已启用 {enabled} 个{usage.data?` · 审计里共记录 ${(usage.data as any)?.total_runs_started??0} 次运行`:""}{usage.error?" · 用量暂不可读（审计日志不可用），用量显示为 0，不编数字":""}</p>}
 {skills.length===0&&!list.loading&&!list.error&&<EmptyState text="还没有技能。"/>}
 {skills.map((s:any)=><SkillCard key={s.id} skill={s} usage={usageById[String(s.id||"")]??0} bindName={bindName[s.id]||""} setBindName={(v:string)=>setBindName(o=>({...o,[s.id]:v}))} busy={busy} onBind={()=>bind(s)} onUnbind={(e:string)=>unbind(s,e)} onDetail={()=>openDetail(s)} onToggle={()=>toggleSkill(s)}/>)}
 <h2>推荐技能</h2><p className="a3-sub">按审计用量推荐（本机启发式，仅供参考）：用得多、还没绑定给任何 Bot 的技能排前面。</p>
 {(()=>{const unbound=skills.filter((s:any)=>!(s.used_by||[]).length).sort((a:any,b:any)=>(usageById[String(b.id||"")]??0)-(usageById[String(a.id||"")]??0));const top=unbound.slice(0,3);if(!top.length)return <p className="a3-sub">暂无可推荐的技能（都有绑定，或暂无用量记录）。</p>;return top.map((s:any)=><article key={"rec"+s.id} className="a3-card"><span className="a3-card-title">{s.name||s.id}</span><span className="a3-tag">推荐</span><span className="a3-sub">用过 {usageById[String(s.id||"")]??0} 次 · 尚未绑定给任何 Bot</span><p>{s.description||"（没有写说明）"}</p><div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>openDetail(s)}>查看详情</button></div></article>)})()}
 <h2>本地技能库目录</h2><p className="a3-sub">只读本地目录里的可装包，不连远程市场；「有更新」只在目录版本确实更高时出现。</p>
 <States loading={catalog.loading} error={catalog.error} empty={false}/>
 {(catalog.data as any)&&packages.length===0&&<p className="a3-sub">本地目录里没有可装的技能包。</p>}
 {packages.map((p:any)=><article key={p.name||p.skill_id} className="a3-card"><span className="a3-card-title">{p.name||p.skill_id}</span><span className="a3-tag">{p.installed?"已安装":p.update_status==="update_available"?"有更新":"未安装"}</span><span className="a3-sub">{p.version?`目录版本 ${p.version}`:""}{p.installed_version?` · 已装 ${p.installed_version}`:""}</span><div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="install"+p.name||(p.installed&&p.update_status!=="update_available")} onClick={()=>install(p)}>{p.update_status==="update_available"?"更新":"安装"}</button></div></article>)}
 <h2>导入 / 本地安装</h2>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="import"} onClick={()=>fileRef.current?.click()}>{busy==="import"?"导入中…":"导入技能（.zip / .md / .json）"}</button><input ref={fileRef} type="file" accept=".zip,.md,.json" hidden onChange={e=>{const f=e.target.files?.[0];if(f)importFile(f);e.target.value=""}}/></div>
 <label className="a3-field">从本机路径安装<input value={localPath} onChange={e=>setLocalPath(e.target.value)} placeholder="例如：/data/skills/my-skill 或技能包 .zip 路径" maxLength={500}/></label>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="install-local"} onClick={installLocal}>本地安装技能</button><span role="status">{msg}</span></div>
 <h2>其他能力面（原始数据）</h2>{EXTRA_GET.map(p=><Extra key={p} path={p}/>)}
 {detail&&<div className="wb-dialog-backdrop" role="dialog" aria-label="技能详情"><div className="wb-dialog"><h2>{detail.name||detail.id}</h2><p className="a3-sub">{detail.version?`版本 ${detail.version} · `:""}{detail.category||"general"} · {detail.enabled?"已启用":"未启用"} · 用过 {usageById[String(detail.id||"")]??0} 次</p><p>{detail.description||"（没有写说明）"}</p><p className="a3-sub">已绑定给：{detail.used_by===null?"绑定表暂不可读":(detail.used_by||[]).length===0?"还没有绑定给任何 Bot":(detail.used_by||[]).join("、")}</p><p className="a3-sub">说明：后端无 GET /v1/skills/{"{id}"} 详情端点，本页由列表行 + 审计 + 文件拼装。</p><h3>审计（最近 20 条）</h3>{detailBusy?<p className="a3-sub">加载中…</p>:detailAudit.length===0?<p className="a3-sub">没有审计记录。</p>:detailAudit.map((a:any,i:number)=><div key={i} className="a3-card"><span className="a3-sub">{a.action||a.event||a.type||"记录"}{a.created_at?` · ${new Date(typeof a.created_at==="number"?a.created_at*1000:a.created_at).toLocaleString()}`:""}{a.actor?` · ${a.actor}`:""}</span><p>{a.detail||a.message||a.summary||""}</p></div>)}<h3>文件</h3>{detailBusy?<p className="a3-sub">加载中…</p>:detailFiles.length===0?<p className="a3-sub">没有文件记录。</p>:detailFiles.map((f:any,i:number)=><div key={i} className="a3-card"><span className="a3-card-title">{f.name||f.path||f.file||"文件"}</span><span className="a3-sub">{f.size?`大小 ${f.size}`:""}</span></div>)}<div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="toggle"+detail.id} onClick={()=>{toggleSkill(detail);setDetail(null)}}>{detail.enabled?"停用":"启用"}</button><button className="wb-quiet-btn" onClick={()=>setDetail(null)}>关闭</button></div></div></div>}
 </section>}
function SkillCard({skill,usage,bindName,setBindName,busy,onBind,onUnbind,onDetail,onToggle}:{skill:any;usage:number;bindName:string;setBindName:(v:string)=>void;busy:string;onBind:()=>void;onUnbind:(e:string)=>void;onDetail:()=>void;onToggle:()=>void}){
 const usedBy:string[]=(skill.used_by||[]);
 return <article className="a3-card"><span className="a3-card-title">{skill.name||skill.id}</span><span className="a3-tag">全 Bot 共用</span><span className="a3-tag">{skill.enabled?"已启用":"未启用"}</span><span className="a3-sub">{skill.version?`版本 ${skill.version} · `:""}{skill.category||"general"} · 用过 {usage} 次</span>
 <p>{skill.description||"（没有写说明）"}</p>
 <p className="a3-sub">已绑定给：{skill.used_by===null?"绑定表暂不可读":usedBy.length===0?"还没有绑定给任何 Bot":usedBy.join("、")}</p>
 {usedBy.map((e:string)=><span key={e} className="a3-tag">{e} <button type="button" className="wb-quiet-btn" disabled={busy==="unbind"+skill.id+e} onClick={()=>onUnbind(e)}>解绑</button></span>)}
 <div className="a3-row"><label>绑定给哪个 Bot<input value={bindName} onChange={e=>setBindName(e.target.value)} placeholder="员工（Bot）名字，须已存在" maxLength={120}/></label><button className="wb-primary-btn" disabled={busy==="bind"+skill.id} onClick={onBind}>绑定</button><button className="wb-quiet-btn" onClick={onDetail}>详情</button><button className="wb-quiet-btn" disabled={busy==="toggle"+skill.id} onClick={onToggle}>{skill.enabled?"停用":"启用"}</button></div>
 </article>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
