#!/usr/bin/env python3
"""E5 s4c: Computers.tsx -- 483-492 / 485/486/488动作 / 493截屏历史 / 495时区。"""
import sys

P = 'console-src/src/pages/Computers.tsx'
s = open(P, encoding='utf-8').read()

def rep(old, new, n=1):
    global s
    assert s.count(old) == n, f'count {s.count(old)} != {n}: {old[:80]}'
    s = s.replace(old, new)

# 1) import e5store.
rep(
"""import {States,EmptyState} from "../lib/ui";""",
"""import {States,EmptyState} from "../lib/ui";
import {e5store} from "../lib/e5store";""")

# 2) header comment: append E5 sub-batch 4 line.
rep(
"""   故活体截图回执在本树无法复测；UI 如实返回拒绝，不冒充已建会话。 */""",
"""   故活体截图回执在本树无法复测；UI 如实返回拒绝，不冒充已建会话。
   E5 子批 4：476 催办在 Approvals 页；483 多窗口 / 484 剪贴板 / 487 声音 /
   489 存储 / 490 清理 / 491 快照 / 492 共享未接入（无对应 actions 种类或端点）；
   485 键盘（key_press/key_text）/ 486 鼠标（mouse_click/mouse_move）/
   488 网络（browser_navigate 打开网址）走 actions 端点，与 371 截图同口径
   （白名单默认拒绝时 UI 如实返回拒绝，活体无法验证）；493 截屏历史
   （审计按 kind=screenshot 过滤）；494 日志已有（loadAudit，本轮修审计时间
   渲染用 ts 字段）；495 时区（e5store.computerTz，审计时间按此时区显示，仅本机）。 */""")

# 3) state: 485/486/488 inputs + 495 tz.
rep(
""" const[selId,setSelId]=React.useState("");const[shot,setShot]=React.useState<any|null>(null);const[audit,setAudit]=React.useState<any[]>([]);""",
""" const[selId,setSelId]=React.useState("");const[shot,setShot]=React.useState<any|null>(null);const[audit,setAudit]=React.useState<any[]>([]);
 const[keyInput,setKeyInput]=React.useState("");const[keyText,setKeyText]=React.useState("");const[mouseX,setMouseX]=React.useState("");const[mouseY,setMouseY]=React.useState("");const[navUrl,setNavUrl]=React.useState("");const[tz,setTz]=React.useState(e5store.computerTz);""")

# 4) doAction helper + fmtAuditTs, after closeSession.
rep(
""" async function closeSession(){if(!selId)return;setBusy("close");setMsg("");try{await api(`/v1/desktop-control/sessions/${encodeURIComponent(selId)}/close`,{method:"POST",body:JSON.stringify({})});setMsg("会话已关闭。");location.reload()}catch(e:any){setMsg(e.message||"关闭未成功，请稍后重试")}finally{setBusy("")}}""",
""" async function closeSession(){if(!selId)return;setBusy("close");setMsg("");try{await api(`/v1/desktop-control/sessions/${encodeURIComponent(selId)}/close`,{method:"POST",body:JSON.stringify({})});setMsg("会话已关闭。");location.reload()}catch(e:any){setMsg(e.message||"关闭未成功，请稍后重试")}finally{setBusy("")}}
 async function doAction(kind:string,params:any,label:string){if(!selId)return;setBusy("act");setMsg("");try{const d:any=await api(`/v1/desktop-control/sessions/${encodeURIComponent(selId)}/actions`,{method:"POST",body:JSON.stringify({kind,params})});setMsg(`${label}已发送，后端回执：${d.ok===false?"失败":"成功"}${d.error?`（${d.error}）`:""}。`)}catch(e:any){setMsg(e.message||`${label}未成功，请稍后重试`)}finally{setBusy("")}}
 const fmtAuditTs=(ts:any)=>{if(ts==null)return "";const t=typeof ts==="number"?ts*1000:Date.parse(String(ts));if(isNaN(t))return "";try{return new Date(t).toLocaleString([],tz?{timeZone:tz}:{})}catch{return new Date(t).toLocaleString()}};""")

# 5) 495 tz UI: always visible, after the intro paragraph.
rep(
"""建会话会如实返回拒绝。</p>""",
"""建会话会如实返回拒绝。</p>
 <div className="wb-page-actions" aria-label="电脑时区"><label>审计时间时区<input aria-label="电脑时区" value={tz} onChange={e=>setTz(e.target.value)} placeholder="例如：Asia/Shanghai，留空=本机时区" maxLength={80}/></label><button className="wb-quiet-btn" onClick={()=>{e5store.setComputerTz(tz.trim());setMsg("电脑时区已保存（仅本机）。")}}>保存时区</button><span className="a3-sub">审计与截屏历史的时间按此时区显示（仅本机）。</span></div>""")

# 6) 485/486/488 UI: action rows inside the session-actions block, after the buttons row.
rep(
""" <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="shot"} onClick={screenshot}>{busy==="shot"?"截图中…":"截图"}</button><button className="wb-quiet-btn" disabled={busy==="audit"} onClick={loadAudit}>看审计</button><button className="wb-quiet-btn" disabled={busy==="close"} onClick={closeSession}>关闭会话</button></div>""",
""" <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="shot"} onClick={screenshot}>{busy==="shot"?"截图中…":"截图"}</button><button className="wb-quiet-btn" disabled={busy==="audit"} onClick={loadAudit}>看审计</button><button className="wb-quiet-btn" disabled={busy==="close"} onClick={closeSession}>关闭会话</button></div>
 <div className="a3-row"><label>按键<input aria-label="按键名" value={keyInput} onChange={e=>setKeyInput(e.target.value)} placeholder="例如：Enter" maxLength={40}/></label><button className="wb-quiet-btn" disabled={busy==="act"} onClick={()=>{const k=keyInput.trim();if(!k){setMsg("先写按键名。");return}doAction("key_press",{keys:[k]},"按键")}}>按键</button><label>键入文字<input aria-label="键入文字" value={keyText} onChange={e=>setKeyText(e.target.value)} placeholder="要键入的文字" maxLength={500}/></label><button className="wb-quiet-btn" disabled={busy==="act"} onClick={()=>{const t=keyText.trim();if(!t){setMsg("先写要键入的文字。");return}doAction("key_text",{text:t},"键入文字")}}>键入文字</button></div>
 <div className="a3-row"><label>横坐标 X<input aria-label="鼠标横坐标" value={mouseX} onChange={e=>setMouseX(e.target.value)} placeholder="例如：400" inputMode="numeric" maxLength={10}/></label><label>纵坐标 Y<input aria-label="鼠标纵坐标" value={mouseY} onChange={e=>setMouseY(e.target.value)} placeholder="例如：300" inputMode="numeric" maxLength={10}/></label><button className="wb-quiet-btn" disabled={busy==="act"} onClick={()=>{const x=Number(mouseX);const y=Number(mouseY);if(!isFinite(x)||!isFinite(y)){setMsg("先写有效的鼠标坐标。");return}doAction("mouse_click",{x,y,button:"left"},"点按")}}>点按</button><button className="wb-quiet-btn" disabled={busy==="act"} onClick={()=>{const x=Number(mouseX);const y=Number(mouseY);if(!isFinite(x)||!isFinite(y)){setMsg("先写有效的鼠标坐标。");return}doAction("mouse_move",{x,y},"移至")}}>移至</button></div>
 <div className="a3-row"><label>打开网址<input aria-label="打开网址" value={navUrl} onChange={e=>setNavUrl(e.target.value)} placeholder="例如：https://example.com" maxLength={500}/></label><button className="wb-quiet-btn" disabled={busy==="act"} onClick={()=>{const u=navUrl.trim();if(!u){setMsg("先写要打开的网址。");return}doAction("browser_navigate",{url:u},"打开网址")}}>打开网址</button></div>
 <p className="a3-sub">键盘 / 鼠标 / 打开网址走 POST /v1/desktop-control/sessions/{"{id}"}/actions；本树白名单默认拒绝，建会话即 403，动作活体无法验证，UI 如实返回拒绝（同 371 截图口径）。网络只做到打开网址，网络状态 / 配置无端点、未接入。</p>""")

# 7) 494 audit rendering fix: use ts + ok/verified/error (entries have no created_at/detail).
rep(
"""<span className="a3-sub">{a.kind||a.action||"动作"}{a.created_at?` · ${new Date(typeof a.created_at==="number"?a.created_at*1000:a.created_at).toLocaleString()}`:""}</span><p>{a.detail||a.summary||""}</p>""",
"""<span className="a3-sub">{a.kind||a.action||"动作"}{a.ts!=null?` · ${fmtAuditTs(a.ts)}`:""}{a.ok===false?" · 失败":a.ok===true?" · 成功":""}{a.verified?" · 已核验":""}{a.actor?` · ${a.actor}`:""}</span><p>{a.error?`错误：${a.error}`:(a.detail||a.summary||"")}</p>""")

# 8) 493 screenshot history, after the audit list block.
rep(
""" {audit.length>0&&<div><h3>会话审计</h3>{audit.map((a:any,i:number)=><div key={i} className="a3-card"><span className="a3-sub">{a.kind||a.action||"动作"}{a.ts!=null?` · ${fmtAuditTs(a.ts)}`:""}{a.ok===false?" · 失败":a.ok===true?" · 成功":""}{a.verified?" · 已核验":""}{a.actor?` · ${a.actor}`:""}</span><p>{a.error?`错误：${a.error}`:(a.detail||a.summary||"")}</p></div>)}</div>}""",
""" {audit.length>0&&<div><h3>会话审计</h3>{audit.map((a:any,i:number)=><div key={i} className="a3-card"><span className="a3-sub">{a.kind||a.action||"动作"}{a.ts!=null?` · ${fmtAuditTs(a.ts)}`:""}{a.ok===false?" · 失败":a.ok===true?" · 成功":""}{a.verified?" · 已核验":""}{a.actor?` · ${a.actor}`:""}</span><p>{a.error?`错误：${a.error}`:(a.detail||a.summary||"")}</p></div>)}</div>}
 <div><h3>截屏历史</h3>{audit.length===0?<p className="a3-sub">截屏历史随审计一起拉取：先点「看审计」。无会话即无审计可查。</p>:audit.filter((a:any)=>a.kind==="screenshot").length===0?<p className="a3-sub">暂无截屏记录。</p>:audit.filter((a:any)=>a.kind==="screenshot").map((a:any,i:number)=><div key={i} className="a3-card"><span className="a3-sub">截图{a.ts!=null?` · ${fmtAuditTs(a.ts)}`:""}{a.ok===false?" · 失败":a.ok===true?" · 成功":""}{a.verified?" · 已核验":""}{a.actor?` · ${a.actor}`:""}</span>{a.error&&<p>错误：{a.error}</p>}</div>)}</div>""")

# 9) 未接入 section (483/484/487/489/490/491/492) before </section>.
rep(
"""</>}
 </section>}""",
"""</>}
 <h2>未接入</h2><p className="a3-sub">多窗口：无多窗口 API（多电脑列表见 375）。剪贴板 / 声音 / 存储 / 清理 / 快照 / 共享：后端 actions 无 clipboard / sound / storage / cleanup / snapshot / share 种类。快照与截图不同：截图是 kind=screenshot 动作（见 371 与截屏历史），快照无端点。</p>
 <div className="wb-page-actions"><button className="wb-quiet-btn" disabled title="未接入：后端无多窗口 API">多窗口</button><button className="wb-quiet-btn" disabled title="未接入：后端 actions 无 clipboard 种类">剪贴板</button><button className="wb-quiet-btn" disabled title="未接入：后端 actions 无 sound 种类">电脑声音</button><button className="wb-quiet-btn" disabled title="未接入：后端 actions 无 storage 种类">电脑存储</button><button className="wb-quiet-btn" disabled title="未接入：后端 actions 无 cleanup 种类">电脑清理</button><button className="wb-quiet-btn" disabled title="未接入：后端无 snapshot 端点">电脑快照</button><button className="wb-quiet-btn" disabled title="未接入：后端 actions 无 share 种类">电脑共享</button></div>
 </section>}""")

open(P, 'w', encoding='utf-8').write(s)
print('e5s4c ok')
sys.exit(0)
