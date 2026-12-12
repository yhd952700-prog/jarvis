import sys
P='console-src/src/pages/Approvals.tsx'
s=open(P,encoding='utf-8').read()
def rep(old,new,tag):
    global s
    n=s.count(old)
    assert n==1,(tag,n)
    s=s.replace(old,new)
    print('OK',tag)

# 1. import e5store
rep('import {useApi,api} from "../lib/api";',
    'import {useApi,api} from "../lib/api";\nimport {e5store} from "../lib/e5store";','import-e5store')

# 2. header comment: E5 subbatch 3 line
rep('   \uff08\u4e0d\u53ef\u64a4\u9500\u5373\u7ea2\u6846 + \u201c\u9ad8\u98ce\u9669\u201d\u7b7e\uff09\u3002 */',
    '   \uff08\u4e0d\u53ef\u64a4\u9500\u5373\u7ea2\u6846 + \u201c\u9ad8\u98ce\u9669\u201d\u7b7e\uff09\u3002\n   E5 \u5b50\u6279 3\uff1a466 \u7b5b\u9009 / 467 \u6392\u5e8f / 468 \u8be6\u60c5\uff08GET /v1/approvals/{id}\uff0c\u56de approval + steps + audit\uff09/\n   469 \u9644\u4ef6\u672a\u63a5\u5165\uff08\u5ba1\u6279\u65e0\u9644\u4ef6\u5b57\u6bb5\uff09/ 470 \u5907\u6ce8\uff08e5store.approvalNote\uff0c\u4ec5\u672c\u673a\uff09/\n   471 \u6a21\u677f\uff08e5store.approvalTemplates\uff0c\u4ec5\u672c\u673a\uff09/ 472 \u65b0\u5efa\u89c4\u5219\u672a\u63a5\u5165\uff08\u65e0\u65b0\u5efa\u89c4\u5219\u7aef\u70b9\uff1b\n   \u5217\u8868/\u64a4\u9500/apply-rules \u771f\u5b9e\uff09/ 473 \u989d\u5ea6\u63d0\u9192\uff08\u663e\u5f0f\u67e5 GET /v1/a2a/usage/caps/{bot_id}\uff0c\n   \u9884\u8b66\u6bd4 0.8\uff1b\u5df2\u5230\u4e0a\u9650\u65f6\u540e\u7aef\u4f1a\u53d1\u4e00\u6761\u5230\u4e0a\u9650\u901a\u77e5\uff09/ 474 \u59d4\u6258\u5373\u5ba1\u6279\u4eba\u5207\u6362\uff08E4 358 \u5df2\u6709\uff09/\n   475 \u5230\u671f\u65f6\u95f4\u5c55\u793a\uff08fmtRemain\uff0c\u5df2\u6709\uff1b\u65e0\u8bbe\u7f6e\u8fc7\u671f\u7aef\u70b9\uff09\u3002 */','header')

# 3. state
rep('const[reasons,setReasons]=useState<Record<string,string>>({});',
    'const[reasons,setReasons]=useState<Record<string,string>>({});\n const[fltKind,setFltKind]=useState("\u5168\u90e8");const[fltQ,setFltQ]=useState("");const[sortBy,setSortBy]=useState("\u670d\u52a1\u7aef\u987a\u5e8f");\n const[notes,setNotes]=useState<Record<string,string>>({});const[tplSel,setTplSel]=useState<Record<string,string>>({});\n const[det,setDet]=useState<any>(null);const[detBusy,setDetBusy]=useState("");\n const[caps,setCaps]=useState<Record<string,any>>({});const[capsBusy,setCapsBusy]=useState(false);const[capsMsg,setCapsMsg]=useState("");','state')

# 4. helpers before ' const s:any=sum.data;'
rep(' const s:any=sum.data;const groups:any[]=(list.data as any)?.groups||[];',
    ''' function noteVal(id:string){return notes[id]??e5store.approvalNote(id)}
 function filteredGroups(){const q=fltQ.trim();const gs=groups.map((g:any)=>{let as=(g.approvals||[]);if(fltKind!=="\u5168\u90e8"&&(g.kind||"\u672a\u5206\u7c7b")!==fltKind)return{...g,approvals:[]};if(q)as=as.filter((a:any)=>`${a.title||""} ${a.action_text||""} ${a.description||""} ${a.risk_note||""}`.includes(q));if(sortBy==="\u5269\u4f59\u65f6\u95f4\u6700\u77ed\u4f18\u5148")as=[...as].sort((x:any,y:any)=>{const rx=x.remaining_seconds??1e9;const ry=y.remaining_seconds??1e9;return rx-ry});else if(sortBy==="\u98ce\u9669\u4f18\u5148")as=[...as].sort((x:any,y:any)=>(isHighRisk(y)?1:0)-(isHighRisk(x)?1:0));return{...g,approvals:as}});return gs.filter((g:any)=>(g.approvals||[]).length>0)}
 async function loadDetail(a:any){const id=String(a.approval_id||a.id);setDetBusy(id);try{const d:any=await api(`/v1/approvals/${id}`);setDet((d as any)?.approval||d)}catch(e:any){setMsg(e.message||"\u8be6\u60c5\u52a0\u8f7d\u5931\u8d25\uff0c\u8bf7\u7a0d\u540e\u518d\u8bd5\u3002")}finally{setDetBusy("")}}
 async function checkCaps(){const ids=[...new Set(groups.flatMap((g:any)=>(g.approvals||[]).map((a:any)=>String(a.bot_id||a.agent_bot||"")).filter(Boolean)))];if(!ids.length){setCapsMsg("\u6ca1\u6709\u5f85\u6279\u5ba1\u6279\u5173\u8054\u7684 Bot\uff0c\u65e0\u989d\u5ea6\u53ef\u67e5\u3002");return}setCapsBusy(true);setCapsMsg("");const n:Record<string,any>={};for(const bid of ids){try{n[bid]=await api(`/v1/a2a/usage/caps/${bid}`)}catch(e:any){n[bid]={error:String(e.message||e)}}}setCaps(n);setCapsBusy(false);setCapsMsg("\u989d\u5ea6\u5df2\u67e5\uff08\u663e\u5f0f\u68c0\u67e5\uff1b\u5df2\u5230\u4e0a\u9650\u65f6\u540e\u7aef\u4f1a\u53d1\u4e00\u6761\u5230\u4e0a\u9650\u901a\u77e5\uff09\u3002")}
 const s:any=sum.data;const groups:any[]=(list.data as any)?.groups||[];''','helpers')

# 5. filter/sort bar after page-actions div
rep(' <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="apply"} onClick={applyRules}>\u6309\u5e38\u9a7b\u89c4\u5219\u5904\u7406\u5f85\u6279</button><button className="wb-quiet-btn" onClick={()=>location.reload()}>\u5237\u65b0</button><span role="status">{msg}</span></div>',
    ''' <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="apply"} onClick={applyRules}>\u6309\u5e38\u9a7b\u89c4\u5219\u5904\u7406\u5f85\u6279</button><button className="wb-quiet-btn" onClick={()=>location.reload()}>\u5237\u65b0</button><span role="status">{msg}</span></div>
 <div className="wb-page-actions" aria-label="\u5ba1\u6279\u7b5b\u9009\u4e0e\u6392\u5e8f"><label>\u7b5b\u9009\u7c7b\u578b<select aria-label="\u7b5b\u9009\u7c7b\u578b" value={fltKind} onChange={e=>setFltKind(e.target.value)}><option value="\u5168\u90e8">\u5168\u90e8\u7c7b\u578b</option>{Array.from(new Set(groups.map((g:any)=>g.kind||"\u672a\u5206\u7c7b"))).map((k:string)=><option key={k} value={k}>{k}</option>)}</select></label><label>\u5173\u952e\u8bcd<input aria-label="\u7b5b\u9009\u5173\u952e\u8bcd" value={fltQ} onChange={e=>setFltQ(e.target.value)} placeholder="\u6807\u9898\u6216\u63cf\u8ff0\u91cc\u7684\u8bcd" maxLength={100}/></label><label>\u6392\u5e8f<select aria-label="\u5ba1\u6279\u6392\u5e8f" value={sortBy} onChange={e=>setSortBy(e.target.value)}><option>\u670d\u52a1\u7aef\u987a\u5e8f</option><option>\u5269\u4f59\u65f6\u95f4\u6700\u77ed\u4f18\u5148</option><option>\u98ce\u9669\u4f18\u5148</option></select></label><span className="a3-sub">\u7b5b\u9009\u4e0e\u6392\u5e8f\u53ea\u5728\u672c\u673a\u8fdb\u884c\uff0c\u4e0d\u6539\u540e\u7aef\u987a\u5e8f\u3002</span></div>''','filter-bar')

# 6. filtered empty state + filtered groups map
rep(' {groups.length===0&&!list.loading&&!list.error&&<EmptyState text="\u6ca1\u6709\u5f85\u6279\u7684\u8bf7\u6c42\u3002"/>}',
    ' {groups.length===0&&!list.loading&&!list.error&&<EmptyState text="\u6ca1\u6709\u5f85\u6279\u7684\u8bf7\u6c42\u3002"/>}\n {filteredGroups().length===0&&groups.length>0&&!list.loading&&!list.error&&<EmptyState text="\u6ca1\u6709\u7b26\u5408\u7b5b\u9009\u7684\u5f85\u6279\u8bf7\u6c42\u3002"/>}','filtered-empty')
rep(' {groups.map((g:any,i:number)=><article',
    ' {filteredGroups().map((g:any,i:number)=><article','groups-map')

# 7. card actions: detail (468) + attachment disabled (469)
rep('onClick={()=>setDlgOpen(o=>({...o,[id]:!o[id]}))}>\u59d4\u6258\u2026</button>',
    'onClick={()=>setDlgOpen(o=>({...o,[id]:!o[id]}))}>\u59d4\u6258\u2026</button><button className="wb-quiet-btn" disabled={!!busy||detBusy===id} onClick={()=>loadDetail(a)}>\u8be6\u60c5</button><button className="wb-quiet-btn" disabled title="\u672a\u63a5\u5165\uff1a\u540e\u7aef\u6682\u65e0\u5ba1\u6279\u9644\u4ef6\u5b57\u6bb5">\u9644\u4ef6</button>','card-actions')

# 8. note (470) + template (471) row after reason label
rep('  <label className="a3-field">\u539f\u56e0\uff08\u62d2\u7edd\u5fc5\u586b\uff0c\u4e5f\u4f1a\u968f\u6279\u51c6\u4e00\u5e76\u8bb0\u5f55\uff09<input value={reasons[id]||""} onChange={e=>setReasons(o=>({...o,[id]:e.target.value}))} placeholder="\u4f8b\u5982\uff1a\u91d1\u989d\u8d85\u9884\u7b97\uff0c\u7b49\u4e0b\u5468\u518d\u6279" maxLength={1000}/></label>',
    '''  <label className="a3-field">\u539f\u56e0\uff08\u62d2\u7edd\u5fc5\u586b\uff0c\u4e5f\u4f1a\u968f\u6279\u51c6\u4e00\u5e76\u8bb0\u5f55\uff09<input value={reasons[id]||""} onChange={e=>setReasons(o=>({...o,[id]:e.target.value}))} placeholder="\u4f8b\u5982\uff1a\u91d1\u989d\u8d85\u9884\u7b97\uff0c\u7b49\u4e0b\u5468\u518d\u6279" maxLength={1000}/></label>
  <label className="a3-field">\u5907\u6ce8\uff08\u4ec5\u672c\u673a\uff09<input aria-label="\u5ba1\u6279\u5907\u6ce8" value={noteVal(id)} onChange={e=>{setNotes(o=>({...o,[id]:e.target.value}));e5store.setApprovalNote(id,e.target.value)}} placeholder="\u7ed9\u8fd9\u9879\u5ba1\u6279\u5199\u4e00\u53e5\u5907\u6ce8\uff0c\u53ea\u4fdd\u5b58\u5728\u672c\u673a\u2026" maxLength={500}/></label>
  <div className="wb-page-actions"><label>\u539f\u56e0\u6a21\u677f<select aria-label="\u539f\u56e0\u6a21\u677f" value={tplSel[id]||""} onChange={e=>{setTplSel(o=>({...o,[id]:e.target.value}));if(e.target.value)setReasons(o=>({...o,[id]:e.target.value}))}}><option value="">\u9009\u62e9\u6a21\u677f\u2026</option>{e5store.approvalTemplates().map((t:string)=><option key={t} value={t}>{t}</option>)}</select></label><button className="wb-quiet-btn" disabled={!(reasons[id]||"").trim()} onClick={()=>{const t=(reasons[id]||"").trim();const cur=e5store.approvalTemplates();if(!cur.includes(t))e5store.setApprovalTemplates([t,...cur]);setMsg("\u6a21\u677f\u5df2\u4fdd\u5b58\uff08\u4ec5\u672c\u673a\uff09\u3002")}}>\u5b58\u4e3a\u6a21\u677f</button></div>''','note-template')

# 9. detail panel (468) before batch actions div
rep(' <div className="wb-page-actions"><span className="a3-sub">\u6279\u91cf\uff1a\u5df2\u9009 ',
    ''' {det&&<div className="a3-panel" role="dialog" aria-label="\u5ba1\u6279\u8be6\u60c5"><h2>\u5ba1\u6279\u8be6\u60c5</h2><p><strong>{det.title||"\u9700\u8981\u4f60\u786e\u8ba4"}</strong></p><p>{det.action_text||det.description||det.risk_note||""}</p><p className="a3-sub">\u72b6\u6001\uff1a{statusLabel(det.status||"pending")}\u3002\u53ef\u64a4\u6027\uff1a{det.reversibility?.label||"\u4e0d\u53ef\u64a4\u9500"}\u3002{fmtRemain(det.remaining_seconds)}{det.decided_at&&<>\u3000\u51b3\u5b9a\u4e8e {new Date(typeof det.decided_at==="number"?det.decided_at*1000:det.decided_at).toLocaleString()}</>}{det.decided_by&&<>\u3000\u7531 {det.decided_by}</>}{det.run?.name&&<>\u3000\u8fd0\u884c\uff1a{det.run.name}\uff08{det.run.status||""}\uff09</>}{det.matched_rule&&<>\u3000\u547d\u4e2d\u5e38\u9a7b\u89c4\u5219\uff1a{det.matched_rule.kind||""}</>}</p>{reasonOf(det)&&<p>\u539f\u56e0\uff1a{reasonOf(det)}</p>}<h3>\u6b65\u9aa4</h3>{(det.steps||[]).length===0?<p className="a3-sub">\u6682\u65e0\u6b65\u9aa4\u3002</p>:<ul>{(det.steps||[]).map((st:any,i:number)=><li key={i}>\u6b65\u9aa4 {st.seq??i+1}\uff1a{st.node_id||st.name||st.step_id||""}\uff08{st.status||""}\uff09</li>)}</ul>}<h3>\u5ba1\u8ba1\u8bb0\u5f55</h3>{(det.audit||[]).length===0?<p className="a3-sub">\u6682\u65e0\u5ba1\u8ba1\u8bb0\u5f55\u3002</p>:<ul>{(det.audit||[]).slice(0,20).map((t:any,i:number)=><li key={i}>{t.timestamp_text||""} {t.action||t.event_type||""} {t.outcome||""}</li>)}</ul>}<div className="wb-page-actions"><button className="wb-quiet-btn" onClick={()=>setDet(null)}>\u5173\u95ed\u8be6\u60c5</button></div></div>}
 <div className="wb-page-actions"><span className="a3-sub">\u6279\u91cf\uff1a\u5df2\u9009 ''','detail-panel')

# 10. 472 note + disabled new-rule button in rules section
rep(' <h2>\u5e38\u9a7b\u89c4\u5219</h2><p className="a3-sub">\u300c\u4ee5\u540e\u90fd\u5141\u8bb8\u300d\u7acb\u4e0b\u7684\u89c4\u5219\uff1a\u540c\u7c7b\u8bf7\u6c42\u4ee5\u540e\u81ea\u52a8\u653e\u884c\u3002\u64a4\u9500\u540e\u4e0d\u518d\u81ea\u52a8\u653e\u884c\u3002</p>',
    ' <h2>\u5e38\u9a7b\u89c4\u5219</h2><p className="a3-sub">\u300c\u4ee5\u540e\u90fd\u5141\u8bb8\u300d\u7acb\u4e0b\u7684\u89c4\u5219\uff1a\u540c\u7c7b\u8bf7\u6c42\u4ee5\u540e\u81ea\u52a8\u653e\u884c\u3002\u64a4\u9500\u540e\u4e0d\u518d\u81ea\u52a8\u653e\u884c\u3002</p>\n <p className="a3-sub">\u65b0\u5efa\u89c4\u5219\u6ca1\u6709\u540e\u7aef\u7aef\u70b9\uff1a\u8981\u7acb\u65b0\u89c4\u5219\uff0c\u8bf7\u5728\u5f85\u6279\u5361\u4e0a\u70b9\u300c\u4ee5\u540e\u90fd\u5141\u8bb8\u300d\u3002</p><div className="wb-page-actions"><button className="wb-quiet-btn" disabled title="\u672a\u63a5\u5165\uff1a\u540e\u7aef\u6682\u65e0\u65b0\u5efa\u81ea\u52a8\u6279\u51c6\u89c4\u5219\u7aef\u70b9\uff0c\u8bf7\u5728\u5f85\u6279\u5361\u4e0a\u70b9\u201c\u4ee5\u540e\u90fd\u5141\u8bb8\u201d\u7acb\u89c4\u5219">\u65b0\u5efa\u89c4\u5219</button></div>','rules-472')

# 11. 473 caps section before closing </section>
rep(' </section>}',
    ''' <h2>\u989d\u5ea6\u63d0\u9192</h2><p className="a3-sub">\u6309 Bot \u67e5\u672c\u6708\u82b1\u8d39\u4e0a\u9650\uff1a\u5230\u4e0a\u9650\u6216\u5230 80% \u9884\u8b66\u7ebf\u5373\u793a\u8b66\u3002\u70b9\u4e00\u6b21\u67e5\u4e00\u6b21\uff0c\u53ea\u67e5\u5f85\u6279\u5ba1\u6279\u5173\u8054\u7684 Bot\u3002</p>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={capsBusy} onClick={checkCaps}>\u68c0\u67e5\u989d\u5ea6</button>{capsMsg&&<span role="status">{capsMsg}</span>}</div>
 {Object.keys(caps).length>0&&<div>{Object.entries(caps).map(([bid,c]:[string,any])=>{const nm=(botList.find((b:any)=>b.id===bid)||{}).name||bid;if(c?.error)return <p key={bid} className="a3-sub">{nm}\uff1a\u989d\u5ea6\u67e5\u8be2\u672a\u6210\u529f\uff08{String(c.error).slice(0,80)}\uff09\u3002</p>;const ratio=c.usage_ratio;return <p key={bid} className="a3-sub">{nm}\uff1a{c.capped?"\u5df2\u5230\u6bcf\u6708\u4e0a\u9650":c.warning?"\u63a5\u8fd1\u4e0a\u9650\uff08\u5df2\u5230 80% \u9884\u8b66\u7ebf\uff09":c.cap_usd!=null?"\u672a\u5230\u4e0a\u9650":"\u672a\u8bbe\u6bcf\u6708\u4e0a\u9650"}{c.cap_usd!=null&&<>\uff08\u4e0a\u9650 $ {c.cap_usd}{ratio!=null&&<>\uff0c\u5df2\u7528 {Math.round(ratio*100)}%</>}{c.cost!=null&&<>\uff0c\u672c\u6708\u5df2\u82b1 $ {c.cost}</>}\uff09</>}</p>})}</div>}
 </section>}''','caps-473')

open(P,'w',encoding='utf-8').write(s)
print('WROTE',len(s.splitlines()),'lines')
