import sys
P='console-src/src/pages/Workbench.tsx'
s=open(P,encoding='utf-8').read()
def rep(old,new,tag):
    global s
    n=s.count(old)
    assert n==1,(tag,n)
    s=s.replace(old,new)
    print('OK',tag)

# 1. fix saveVoiceThreshold field names (interrupt_min_ms / interrupt_cooldown_ms, pass-through)
rep('body:JSON.stringify({min_silence_duration_ms:v,interrupt_threshold_ms:voiceSettings.interrupt_threshold_ms})',
'body:JSON.stringify({min_silence_duration_ms:v,interrupt_min_ms:voiceSettings.interrupt_min_ms,interrupt_cooldown_ms:voiceSettings.interrupt_cooldown_ms})','voice-fields')

# 2. loadDetail: usage + runs success + voice settings
rep('try{const d:any=await api("/v1/routines");setBotRoutines((d.routines||[]).filter((r:any)=>r.agent_bot===bot.name||r.agent_bot===bot.id))}catch{setBotRoutines([])}',
'''try{const d:any=await api("/v1/routines");const rs=(d.routines||[]).filter((r:any)=>r.agent_bot===bot.name||r.agent_bot===bot.id);setBotRoutines(rs);let ok=0,total=0;for(const r of rs){try{const rd:any=await api(`/v1/routines/${r.routine_id}/runs`);for(const u of (rd.runs||[])){total++;const st=String(u.status||"").toLowerCase();if(st==="success"||st==="succeeded"||st==="completed"||st==="ok")ok++}}catch{}}setBotSuccess(total?`${Math.round(ok/total*100)}%（${ok}/${total} 次运行）`:"暂无运行记录")}catch{setBotRoutines([]);setBotSuccess("暂无运行记录")}try{const u:any=await api(`/v1/a2a/usage/bot/${bot.id}`);setBotUsage(u)}catch{setBotUsage(null)}try{const v:any=await api("/v1/voice/settings");setVoiceSettings(v)}catch{setVoiceSettings(null)}''','loadDetail')

# 3. profile sync effect after [selId] effect
rep(' },[selId]);',
' },[selId]);\n useEffect(()=>{if(detailTab==="profile"&&sel){setProfileJob(sel.job||"");setProfileColor(sel.color||"#e8821e");setProfileShape(sel.shape||"flower");setProfileModel(sel.model_id||"");setProfileMsg("")}},[detailTab,selId]);','profile-sync')

# 4. info tab: deactivate button before delete
rep('<button className="wb-quiet-btn" onClick={()=>{setDeleteConfirm(true)}}>删除 Bot</button>',
'<button className="wb-quiet-btn" onClick={()=>toggleDeactivate(sel.id)}>{deactivatedIds.includes(sel.id)?"取消停用":"停用 Bot"}</button><button className="wb-quiet-btn" onClick={()=>{setDeleteConfirm(true)}}>删除 Bot</button>','deact-btn')

# 5. info tab sections after actions row line
lines=s.split('\n')
for idx,l in enumerate(lines):
    if 'onClick={()=>{setDeleteConfirm(true)}}>删除 Bot</button>' in l:
        sections='''    <h3>简介</h3><p>{sel.brief||"（创建时未写简介）"}</p><p className="a3-sub">简介只读：创建时写入，改简介请改角色（见画像编辑）。</p>
    <h3>创建时间</h3><p>{fmtBotCreated(sel.created_at)}</p>
    <h3>用量（本月）</h3>{botUsage?<p>任务数：{botUsage.calls??0} 次 · 成功率：{botSuccess||"暂无运行记录"}{botUsage.cost==null?" · 平均花费：未定价模型（费用为 null，不按 0 元算）":` · 平均花费：$${(botUsage.calls?(botUsage.cost/botUsage.calls):0).toFixed(4)}`}</p>:<p className="a3-sub">用量读取中…</p>}<p className="a3-sub">任务数与平均花费走 GET /v1/a2a/usage/bot/{id}（按模型 token 与厂商价目算）。成功率口径：该 Bot 例行程序最近运行成功占比，无运行记录时如实显示“暂无运行记录”，不编数字。最近活跃：{sel.last_message?new Date(sel.last_message.created_at*1000).toLocaleString():"暂无消息"}</p>
    <h3>详情页标签</h3><div className="wb-page-actions">{botTags.map(t=><span key={t} className="a3-tag">{t} <button type="button" aria-label={`删标签 ${t}`} onClick={()=>{const n=botTags.filter(x=>x!==t);setBotTags(n);e5store.setBotTags(sel.id,n)}}>×</button></span>)}<input aria-label="新标签" value={tagInput} maxLength={20} onChange={e=>setTagInput(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&tagInput.trim()){const n=[...botTags,tagInput.trim()];setBotTags(n);e5store.setBotTags(sel.id,n);setTagInput("")}}} placeholder="新标签，回车添加"/><button type="button" className="wb-quiet-btn" onClick={()=>{if(!tagInput.trim())return;const n=[...botTags,tagInput.trim()];setBotTags(n);e5store.setBotTags(sel.id,n);setTagInput("")}}>加标签</button></div><p className="a3-sub">标签只保存在本机。</p>
    <h3>声音设置</h3>{voiceSettings?<div className="a3-row"><label>静音阈值（后端）<select aria-label="静音阈值" value={voiceSettings.min_silence_duration_ms} onChange={e=>saveVoiceThreshold(Number(e.target.value))}>{[400,600,800,1200].map(v=><option key={v} value={v}>{v}ms</option>)}</select></label><label>朗读音量（仅本机）<input type="range" min={0} max={100} value={voiceVolume} onChange={e=>{const v=Number(e.target.value);setVoiceVolume(v);e5store.setVoiceVolume(v)}}/>{voiceVolume}%</label></div>:<p className="a3-sub">语音设置读取中…</p>}<p className="a3-sub">静音阈值走 PUT /v1/voice/settings（只认 400/600/800/1200 四档；打断阈值沿用后端当前值）。{profileMsg}</p>
    <h3>语言设置</h3><p><a href="#/p/settings">去设置页切换语言</a>（与设置页共用 jarvis.lang.v1）。</p>
    <h3>回复长度</h3><select aria-label="回复长度" value={replyLength} onChange={e=>{setReplyLength(e.target.value);if(selId)e5store.setReplyLength(selId,e.target.value)}}><option>标准</option><option>简短</option><option>详细</option></select><p className="a3-sub">仅本机：简短/详细时在消息后附一句提醒；标准不附加。聊天流式请求没有回复长度参数，不能强制。</p>
    <h3>记忆开关</h3><label><input type="checkbox" checked={!memoryOff} onChange={e=>{const off=!e.target.checked;setMemoryOff(off);if(selId)e5store.setMemoryOff(selId,off)}}/> 记住这次对话（记忆开）</label><p className="a3-sub">仅本机：关时在消息后附一句提醒，请模型不要把这次对话写入长期记忆；后端没有记忆开关端点，不能强制。</p>'''
        lines.insert(idx+1,sections)
        print('OK info-sections')
        break
else:
    raise SystemExit('actions row line not found')
s='\n'.join(lines)

# 6. memory delete button
rep('{memory.map((e:any,i:number)=><li key={e.id||i} className="a3-card"><span>{e.text||e.content||""}</span>{Array.isArray(e.tags)&&e.tags.length?<span className="a3-tag">{e.tags.join(" · ")}</span>:null}</li>)}',
'{memory.map((e:any,i:number)=><li key={e.id||i} className="a3-card"><span>{e.text||e.content||""}</span>{Array.isArray(e.tags)&&e.tags.length?<span className="a3-tag">{e.tags.join(" · ")}</span>:null}{e.id&&<button className="wb-quiet-btn" onClick={()=>deleteMemoryEntry(String(e.id))}>{confirmMemDel===String(e.id)?"确认删除":"删除记忆"}</button>}</li>)}','mem-del')

# 7. skills list after routines section
rep('<p><a href="#/p/routines">去例行程序页</a></p>',
'''<p><a href="#/p/routines">去例行程序页</a></p>
    <h3>技能列表</h3>{sel.tools===undefined||sel.tools===null?<p className="a3-sub">工具不限制（沿用全局工具开关）。</p>:sel.tools.length===0?<p className="a3-sub">未启用任何工具。</p>:<ul className="a3-list">{sel.tools.map((t:string)=><li key={t} className="a3-card"><span>{t}</span></li>)}</ul>}<p><a href="#/p/CapabilityCenter">去能力中心</a></p>''','skills')

# 8. open computer button after LiveComputer
rep('<LiveComputer botId={sel.id} botName={sel.name} />',
'<LiveComputer botId={sel.id} botName={sel.name} /><p><button className="wb-quiet-btn" onClick={()=>{location.hash="#/p/computers"}}>打开电脑</button></p><p className="a3-sub">打开电脑跳到电脑页（本机跳转）。</p>','open-computer')

# 9. profile edit section before 欢迎语
rep('<h3>欢迎语（仅本机）</h3>',
'''<h3>编辑画像</h3><div className="a3-row"><label>角色<input aria-label="画像角色" value={profileJob} maxLength={200} onChange={e=>setProfileJob(e.target.value)}/></label><label>颜色<select aria-label="画像颜色" value={profileColor} onChange={e=>setProfileColor(e.target.value)}>{AVATAR_COLORS.map(([label,hex])=><option key={hex} value={hex}>{label}</option>)}</select></label><label>形状<select aria-label="画像形状" value={profileShape} onChange={e=>setProfileShape(e.target.value)}>{AVATAR_SHAPES.map(([v,label])=><option key={v} value={v}>{label}</option>)}</select></label><label>模型<select aria-label="画像模型" value={profileModel} onChange={e=>setProfileModel(e.target.value)}><option value="">默认模型</option>{models.map((m:any)=>{const v=m.id||m.name||m.model||"";return <option key={v} value={v}>{m.display_name||m.model||m.name||v}</option>})}</select></label></div><div className="wb-page-actions"><button className="wb-primary-btn" onClick={saveProfile}>保存画像</button>{profileMsg&&<span role="status">{profileMsg}</span>}</div><p className="a3-sub">画像编辑走 PATCH /v1/workbench/bots/{id}（角色/颜色/形状/模型）；简介不在 PATCH 字段里，见详细信息 tab。</p>
<h3>欢迎语（仅本机）</h3>''','profile-edit')

open(P,'w',encoding='utf-8').write(s)
print('WROTE',len(s.splitlines()),'lines')
