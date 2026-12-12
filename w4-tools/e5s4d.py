#!/usr/bin/env python3
"""E5 s4d: Routines.tsx -- 496模板 / 497分组 / 498搜索 / 499导出。"""
import sys

P = 'console-src/src/pages/Routines.tsx'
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
"""   POST /{id}/enable|disable|run。触发作业走 LocalScheduler
   （jarvis.routine.fire），执行记录见 GET /v1/scheduler/jobs。 */""",
"""   POST /{id}/enable|disable|run。触发作业走 LocalScheduler
   （jarvis.routine.fire），执行记录见 GET /v1/scheduler/jobs。
   E5 子批 4：496 模板（e5store.saveRoutineTemplate / routineTemplates，存为模板 +
   从模板创建，仅本机）/ 497 分组（e5store.setRoutineGroup / routineGroup，
   每行分组指派 + 分组过滤，仅本机）/ 498 搜索（名字 / 指令本机过滤）/
   499 导出（列表导出 JSON 下载，本机）/ 500 失败重跑已有（runNow 走
   POST /v1/routines/{id}/run）。 */""")

# 3) main-component state: search / group filter / template select.
rep(
""" const[costLimit,setCostLimit]=useState("");const[costPeriod,setCostPeriod]=useState("day");""",
""" const[costLimit,setCostLimit]=useState("");const[costPeriod,setCostPeriod]=useState("day");
 const[q,setQ]=useState("");const[grpFlt,setGrpFlt]=useState("全部");const[tplSel,setTplSel]=useState("");""")

# 4) filtered list + group options + template apply + export, after failedJobs line.
rep(
""" const failedJobs=useApi("/v1/scheduler/jobs?status=failed&limit=20");""",
""" const failedJobs=useApi("/v1/scheduler/jobs?status=failed&limit=20");
 const grpOpts=Array.from(new Set(routines.map((r:any)=>e5store.routineGroup(r.routine_id||r.id)).filter(Boolean)));
 const shown=routines.filter((r:any)=>{if(q.trim()&&!`${r.name||""} ${r.action_text||""}`.includes(q.trim()))return false;if(grpFlt!=="全部"&&e5store.routineGroup(r.routine_id||r.id)!==grpFlt)return false;return true});
 function applyTemplate(id:string){const t=e5store.routineTemplates().find((x:any)=>x.id===id);if(!t)return;setName(t.name);setSchedule(t.schedule||"");setScheduleText(t.schedule||"");setMsg(`已从模板填入：${t.name}。`)}
 function exportRoutines(){const blob=new Blob([JSON.stringify(shown,null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="jarvis-routines.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}""")

# 5) controls row: search + group filter + from-template + export, before the list States.
rep(
""" <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&routines.length===0}/>
 {routines.length===0&&!list.loading&&!list.error&&<EmptyState text="还没有例行程序。"/>}
 {routines.map((r:any)=><RoutineRow key={r.routine_id||r.id} r={r} busy={busy} onToggleEnabled={()=>toggleEnabled(r)} onToggleAuto={()=>toggleAuto(r)} onRun={()=>runNow(r)} onDuplicate={()=>duplicate(r)} setMsg={setMsg}/>)}""",
""" <div className="wb-page-actions" aria-label="例行程序搜索与分组"><label>搜索<input aria-label="搜索例行程序" value={q} onChange={e=>setQ(e.target.value)} placeholder="名字或指令里的词" maxLength={100}/></label><label>分组<select aria-label="例行程序分组筛选" value={grpFlt} onChange={e=>setGrpFlt(e.target.value)}><option value="全部">全部分组</option>{grpOpts.map((g:string)=><option key={g} value={g}>{g}</option>)}</select></label><label>从模板创建<select aria-label="例行程序模板" value={tplSel} onChange={e=>{setTplSel(e.target.value);if(e.target.value)applyTemplate(e.target.value)}}><option value="">选择模板…</option>{e5store.routineTemplates().map((t:any)=><option key={t.id} value={t.id}>{t.name}</option>)}</select></label><button className="wb-quiet-btn" onClick={exportRoutines}>导出 JSON</button><span className="a3-sub">搜索与分组只在本机过滤；模板只保存在本机。</span></div>
 <States loading={list.loading} error={list.error} empty={!list.loading&&!list.error&&routines.length===0}/>
 {routines.length===0&&!list.loading&&!list.error&&<EmptyState text="还没有例行程序。"/>}
 {shown.length===0&&routines.length>0&&!list.loading&&!list.error&&<EmptyState text="没有符合筛选的例行程序。"/>}
 {shown.map((r:any)=><RoutineRow key={r.routine_id||r.id} r={r} busy={busy} onToggleEnabled={()=>toggleEnabled(r)} onToggleAuto={()=>toggleAuto(r)} onRun={()=>runNow(r)} onDuplicate={()=>duplicate(r)} setMsg={setMsg}/>)}""")

# 6) RoutineRow: group state.
rep(
""" const[newSchedule,setNewSchedule]=useState("");const[newWindowStart,setNewWindowStart]=useState("");const[newWindowEnd,setNewWindowEnd]=useState("");const[newCostLimit,setNewCostLimit]=useState("");const[newCostPeriod,setNewCostPeriod]=useState("day");const[editing,setEditing]=useState(false);""",
""" const[newSchedule,setNewSchedule]=useState("");const[newWindowStart,setNewWindowStart]=useState("");const[newWindowEnd,setNewWindowEnd]=useState("");const[newCostLimit,setNewCostLimit]=useState("");const[newCostPeriod,setNewCostPeriod]=useState("day");const[editing,setEditing]=useState(false);
 const[grp,setGrp]=useState(()=>e5store.routineGroup(r.routine_id||r.id));""")

# 7) RoutineRow: group tag in the header.
rep(
""" return <article className="a3-panel"><h2>{r.name}<span className="a3-tag">{modeTag}</span>{r.auto_paused?<span className="a3-tag">已自动暂停</span>:null}</h2>""",
""" return <article className="a3-panel"><h2>{r.name}<span className="a3-tag">{modeTag}</span>{e5store.routineGroup(r.routine_id||r.id)&&<span className="a3-tag">{e5store.routineGroup(r.routine_id||r.id)}</span>}{r.auto_paused?<span className="a3-tag">已自动暂停</span>:null}</h2>""")

# 8) RoutineRow: group assign + save-as-template buttons in the actions row.
rep(
"""onClick={loadRuns}>{runsBusy?"日志加载中…":showRuns?"收起日志":"日志"}</button></div>""",
"""onClick={loadRuns}>{runsBusy?"日志加载中…":showRuns?"收起日志":"日志"}</button><label>分组<input aria-label="例行程序分组" value={grp} onChange={e=>setGrp(e.target.value)} placeholder="例如：询盘" maxLength={40}/></label><button className="wb-quiet-btn" onClick={()=>{e5store.setRoutineGroup(r.routine_id||r.id,grp.trim());setMsg("分组已保存（仅本机）。")}}>保存分组</button><button className="wb-quiet-btn" onClick={()=>{e5store.saveRoutineTemplate({id:r.routine_id||r.id,name:r.name||"例行程序",schedule:r.schedule||r.schedule_text||""});setMsg("已存为模板（仅本机）。")}}>存为模板</button></div>""")

open(P, 'w', encoding='utf-8').write(s)
print('e5s4d ok')
sys.exit(0)
