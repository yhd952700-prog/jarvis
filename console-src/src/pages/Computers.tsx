import React from "react";
import {useApi,api} from "../lib/api";
import {authHeaders} from "../auth";
import {States,EmptyState} from "../lib/ui";
/* E4 子批 2：371 电脑截图（desktop-control actions kind=screenshot）与
   374 电脑重启（未接入：后端 actions 种类核查无 restart/reboot）。
   口径：控制台内控制面，只做会话 + 动作 + 审计，不做实时屏幕控制；
   截图后端仅回 sha256 与字节数，不含实时画面，UI 如实说明。
   白名单实测（2026-12-10）：网关以默认 deny_all_whitelist 建 desktop-control
   服务，B3 白名单数据面尚未接线——任何 Bot 建会话均返回 403 whitelist_denied，
   故活体截图回执在本树无法复测；UI 如实返回拒绝，不冒充已建会话。 */
export default function Computers(){
 const list=useApi("/v1/desktop-control/sessions");
 const lan=useApi("/v1/lan-access/devices");
 const devices:any[]=(lan.data as any)?.devices||(Array.isArray(lan.data)?lan.data:[]);
 const[botKey,setBotKey]=React.useState("");const[actor,setActor]=React.useState("");const[msg,setMsg]=React.useState("");const[busy,setBusy]=React.useState("");
 const[selId,setSelId]=React.useState("");const[shot,setShot]=React.useState<any|null>(null);const[audit,setAudit]=React.useState<any[]>([]);
 const sessions:any[]=(list.data as any)?.sessions||(Array.isArray(list.data)?list.data:[]);
 async function create(){if(!botKey.trim()){setMsg("先写 bot_key（要控制的电脑/机器人标识）。");return}setBusy("create");setMsg("");try{const r=await fetch("/v1/desktop-control/sessions",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({bot_key:botKey.trim(),actor:actor.trim()||undefined})});if(!r.ok){let code="";let detail="";try{const j=await r.json();code=j?.detail?.code||j?.code||"";detail=j?.detail?.message||j?.detail||""}catch{}if(code==="whitelist_denied"||/whitelist|not granted/i.test(detail))throw new Error("WL_DENIED");if(typeof detail==="string"&&detail.trim())throw new Error(detail);throw new Error(`请求未成功（${r.status}），请稍后重试`)}const d=await r.json();setMsg(`已创建会话：${d.session?.id||d.id||""}。`);setBotKey("");setActor("");location.reload()}catch(e:any){setMsg(e.message==="WL_DENIED"?"建会话被拒：该 Bot 未获电脑操控白名单授权（后端白名单默认拒绝，待 B3 数据面接入后授权）。":(e.message||"创建未成功，请稍后重试"))}finally{setBusy("")}}
 async function screenshot(){if(!selId)return;setBusy("shot");setMsg("");setShot(null);try{const d:any=await api(`/v1/desktop-control/sessions/${encodeURIComponent(selId)}/actions`,{method:"POST",body:JSON.stringify({kind:"screenshot",params:{}})});setShot(d);setMsg("截图动作已执行。")}catch(e:any){setMsg(e.message||"截图未成功，请稍后重试")}finally{setBusy("")}}
 async function loadAudit(){if(!selId)return;setBusy("audit");try{const d:any=await api(`/v1/desktop-control/sessions/${encodeURIComponent(selId)}/audit`);setAudit((d as any)?.entries||(d as any)?.audit||(Array.isArray(d)?d:[]))}catch(e:any){setMsg(e.message||"审计未成功，请稍后重试")}finally{setBusy("")}}
 async function closeSession(){if(!selId)return;setBusy("close");setMsg("");try{await api(`/v1/desktop-control/sessions/${encodeURIComponent(selId)}/close`,{method:"POST",body:JSON.stringify({})});setMsg("会话已关闭。");location.reload()}catch(e:any){setMsg(e.message||"关闭未成功，请稍后重试")}finally{setBusy("")}}
 return <section className="wb-page" data-page="Computers"><h1>电脑</h1><p className="a3-sub">控制台内控制面：建会话、发动作、看审计。不做实时屏幕控制；截图只回哈希与字节数，没有实时画面。建会话需 Bot 获电脑操控白名单授权——当前后端白名单默认拒绝（B3 数据面待接入），建会话会如实返回拒绝。</p>
 <h2>多电脑（375）</h2>
 <p className="a3-sub">局域网内已接入的电脑（GET /v1/lan-access/devices，仅本机可读）。桌面控制会话（下）是每台电脑的控制面入口；本页不做实时屏幕控制。</p>
 {lan.loading?<p className="a3-sub">设备列表读取中…</p>:lan.error?<div className="wb-notice" role="alert">{lan.error}</div>:devices.length===0?<p className="a3-sub">{(lan.data as any)?.enabled===false?"手机访问未开启，局域网设备列表为空。":"局域网内暂无已接入的电脑。"}</p>:<table className="wb-table"><thead><tr><th>设备</th><th>地址</th><th>状态</th></tr></thead><tbody>{devices.map((d:any,i:number)=><tr key={i}><td>{d.name||d.id||d.device_id||"未命名设备"}</td><td>{d.ip||d.address||"—"}</td><td>{d.status||(d.online?"在线":"—")}</td></tr>)}</tbody></table>}
 <h2>电脑重启</h2><div className="wb-page-actions"><button className="wb-quiet-btn" disabled title="未接入：后端 actions 无 restart/reboot 种类">重启电脑</button></div>
 <p className="a3-sub">重启未接入：后端 desktop-control actions 种类核查无 restart/reboot，只有 mouse/key/scroll/screenshot/browser 等。</p>
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&sessions.length===0}/>
 {sessions.length===0&&!list.loading&&!list.error&&<EmptyState text="还没有电脑会话。"/>}
 {sessions.map((s:any)=>{const id=s.session_id||s.id;return <div key={id} className={"a3-card"+(selId===id?" wb-card-selected":"")}><span className="a3-card-title">{s.bot_key||id}</span><span className="a3-sub">{s.state||s.status||""}{s.actor?` · 操作者 ${s.actor}`:""}{s.created_at?` · ${new Date(typeof s.created_at==="number"?s.created_at*1000:s.created_at).toLocaleString()}`:""}</span><div className="wb-page-actions"><button className="wb-primary-btn" onClick={()=>{setSelId(id);setShot(null);setAudit([])}}>{selId===id?"已选中":"选中"}</button></div></div>})}
 <h2>新建会话</h2><div className="a3-row"><label>bot_key<input value={botKey} onChange={e=>setBotKey(e.target.value)} placeholder="例如：office-pc-01" maxLength={120}/></label><label>操作者（可选）<input value={actor} onChange={e=>setActor(e.target.value)} placeholder="例如：Hughes" maxLength={120}/></label></div>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="create"} onClick={create}>创建会话</button><span role="status">{msg}</span></div>
 {selId&&<><h2>会话动作</h2><p className="a3-sub">当前会话：{selId}</p>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="shot"} onClick={screenshot}>{busy==="shot"?"截图中…":"截图"}</button><button className="wb-quiet-btn" disabled={busy==="audit"} onClick={loadAudit}>看审计</button><button className="wb-quiet-btn" disabled={busy==="close"} onClick={closeSession}>关闭会话</button></div>
 {shot&&<div className="a3-panel"><h3>截图结果</h3><p className="a3-sub">后端仅回哈希与字节数，不含图片——这里没有实时画面可展示，这是后端口径，不是前端缺图。</p><p>sha256：{shot.sha256||shot.hash||"—"}</p><p>字节数：{shot.bytes ?? shot.size ?? "—"}{shot.width?` · ${shot.width}×${shot.height}`:""}</p></div>}
 {audit.length>0&&<div><h3>会话审计</h3>{audit.map((a:any,i:number)=><div key={i} className="a3-card"><span className="a3-sub">{a.kind||a.action||"动作"}{a.created_at?` · ${new Date(typeof a.created_at==="number"?a.created_at*1000:a.created_at).toLocaleString()}`:""}</span><p>{a.detail||a.summary||""}</p></div>)}</div>}</>}
 </section>}
