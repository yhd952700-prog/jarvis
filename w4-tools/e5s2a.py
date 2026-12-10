import sys
P='console-src/src/pages/Workbench.tsx'
s=open(P,encoding='utf-8').read()
def rep(old,new,tag):
    global s
    n=s.count(old)
    assert n==1,(tag,n)
    s=s.replace(old,new)
    print('OK',tag)

# 1. state
rep('const[avatarMsg,setAvatarMsg]=useState("");',
'''const[avatarMsg,setAvatarMsg]=useState("");
 const[pinnedMsgIds,setPinnedMsgIds]=useState<string[]>(()=>e5store.pinnedMsgs(sessionId));
 const[sessNote,setSessNote]=useState(()=>e5store.sessNote(sessionId));
 const[noteOpen,setNoteOpen]=useState(false);
 const[archivedSess,setArchivedSess]=useState<string[]>(()=>e5store.archivedSessions());
 const[reactions,setReactions]=useState<Record<string,string>>(()=>e5store.reactions(sessionId));
 const[composerLarge,setComposerLarge]=useState(()=>e5store.composerLarge());
 const[sendMode,setSendMode]=useState(()=>e5store.sendMode());
 const[replyLength,setReplyLength]=useState(()=>selId?e5store.replyLength(selId):"标准");
 const[memoryOff,setMemoryOff]=useState(()=>selId?e5store.memoryOff(selId):false);
 const[botTags,setBotTags]=useState<string[]>(()=>selId?e5store.botTags(selId):[]);
 const[deactivatedIds,setDeactivatedIds]=useState<string[]>(()=>e5store.deactivatedBots());
 const[speakIdx,setSpeakIdx]=useState(-1);
 const[speakMsg,setSpeakMsg]=useState("");
 const[imgZoom,setImgZoom]=useState<{src:string;name:string}|null>(null);
 const[preview,setPreview]=useState<{name:string;path:string}|null>(null);
 const[previewText,setPreviewText]=useState("");
 const[previewErr,setPreviewErr]=useState("");
 const[botUsage,setBotUsage]=useState<any|null>(null);
 const[botSuccess,setBotSuccess]=useState("");
 const[voiceSettings,setVoiceSettings]=useState<any|null>(null);
 const[voiceVolume,setVoiceVolume]=useState(()=>e5store.voiceVolume());
 const[tagInput,setTagInput]=useState("");
 const[codeCopied,setCodeCopied]=useState("");
 const[confirmMemDel,setConfirmMemDel]=useState("");
 const[headMsg,setHeadMsg]=useState("");
 const[profileJob,setProfileJob]=useState("");
 const[profileColor,setProfileColor]=useState("#e8821e");
 const[profileShape,setProfileShape]=useState("flower");
 const[profileModel,setProfileModel]=useState("");
 const[profileMsg,setProfileMsg]=useState("");
 const audioRef=useRef<HTMLAudioElement|null>(null);''','state')

# 2. [selId] effect reload
rep('setFavIds(e5store.favMsgs(sessionId));setShowFavOnly(false);',
'setFavIds(e5store.favMsgs(sessionId));setShowFavOnly(false);setPinnedMsgIds(e5store.pinnedMsgs(sessionId));setSessNote(e5store.sessNote(sessionId));setReactions(e5store.reactions(sessionId));setReplyLength(selId?e5store.replyLength(selId):"标准");setMemoryOff(selId?e5store.memoryOff(selId):false);setBotTags(selId?e5store.botTags(selId):[]);setSpeakIdx(-1);setSpeakMsg("");','sel-effect')

# 3. sendNow: deactivated guard + reply-length / memory-off hints
rep('async function sendNow(text:string){if(!text.trim())return;',
'''async function sendNow(text:string){if(!text.trim())return;
 if(selId&&deactivatedIds.includes(selId)){setErr("该 Bot 已停用（仅本机），先取消停用再发消息。");return}
 if(replyLength==="简短")text+="\\n（请简短回答。）";else if(replyLength==="详细")text+="\\n（请详细回答。）";
 if(memoryOff)text+="\\n（这次对话请不要写入长期记忆。）";''','sendNow')

# 4. helpers after toggleFav line
lines=s.split('\n')
for idx,l in enumerate(lines):
    if 'function toggleFav(m:Msg){' in l:
        helpers='''function togglePinMsg(m:Msg){const k=msgKey(m);setPinnedMsgIds(f=>{const n=f.includes(k)?f.filter(x=>x!==k):[...f,k];e5store.setPinnedMsgs(sessionRef.current,n);return n})}
function toggleReaction(m:Msg,emoji:string){const k=msgKey(m);setReactions(r=>{const n={...r};if(n[k]===emoji)delete n[k];else n[k]=emoji;e5store.setReactions(sessionRef.current,n);return n})}
function isImgAtt(a:any){return /\\.(png|jpe?g|gif|webp)$/i.test(a?.name||"")}
async function openPreview(a:any){setPreview({name:a.name,path:a.path});setPreviewText("");setPreviewErr("");if(isImgAtt(a))return;try{const r=await fetch(`/v1/files/download?path=${encodeURIComponent(a.path)}`,{credentials:"include",headers:authHeaders()});if(!r.ok)throw new Error(`预览未成功（${r.status}）。`);const ct=r.headers.get("Content-Type")||"";if(!/text|json|javascript|xml|csv/.test(ct)&&!/\\.(txt|md|json|csv|log|xml|html?)$/i.test(a.name||"")){setPreviewErr("此类型不支持在线预览，请下载查看。");return}const t=await r.text();setPreviewText(t.slice(0,20000))}catch(e:any){setPreviewErr(e.message||"预览未成功。")}}
async function speakMsg(i:number,text:string){if(speakIdx===i){audioRef.current?.pause();setSpeakIdx(-1);return}try{audioRef.current?.pause()}catch{}setSpeakMsg("");setSpeakIdx(i);try{const r=await fetch("/v1/voice/speak",{method:"POST",credentials:"include",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({text:text.slice(0,2000)})});if(!r.ok){let d="";try{const j=await r.json();d=j?.detail?.message||j?.detail||""}catch{}throw new Error(typeof d==="string"&&d?d:`朗读未成功（${r.status}）。`)}const blob=await r.blob();const url=URL.createObjectURL(blob);const a=new Audio(url);a.volume=Math.min(1,Math.max(0,voiceVolume/100));audioRef.current=a;a.onended=()=>{setSpeakIdx(-1);setTimeout(()=>URL.revokeObjectURL(url),5000)};await a.play()}catch(e:any){setSpeakMsg(e.message||"朗读未成功。");setSpeakIdx(-1)}}
function linkDomain(u:string){try{return new URL(u).hostname}catch{return u}}
function linkify(t:string){const segs=t.split(/(https?:\\/\\/[^\\s)）]+)/g);return segs.map((x,i)=>/^https?:\\/\\//.test(x)?<span key={i}><a href={x} target="_blank" rel="noreferrer">{x}</a><span className="wb-link-card" title="链接预览（仅本机：只显示域名，不联网取标题）">{linkDomain(x)} · 在新标签页打开</span></span>:<span key={i}>{x}</span>)}
function exportTableCsv(rows:string[][]){const csv=rows.map(r=>r.map(c=>`"${String(c).replace(/"/g,'""')}"`).join(",")).join("\\n");const blob=new Blob(["\\uFEFF"+csv],{type:"text/csv;charset=utf-8"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="jarvis-table.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
function renderRichText(text:string,msgIdx:number){const parts=text.split(/(```[\\s\\S]*?```)/g);const out:any[]=[];parts.forEach((part,pi)=>{if(part.startsWith("```")){const body=part.replace(/^```[a-zA-Z]*\\n?/,"").replace(/```$/,"");const key=`code-${msgIdx}-${pi}`;out.push(<pre key={key} className="wb-code"><code>{body}</code><button type="button" className="wb-quiet-btn wb-code-copy" onClick={()=>{copyMsg(msgIdx,body);setCodeCopied(key);setTimeout(()=>setCodeCopied(c=>c===key?"":c),1500)}}>{codeCopied===key?"已复制代码":"复制代码"}</button></pre>);return}const lines=part.split("\\n");let buf:string[]=[];let tbl:string[]=[];const flushText=()=>{if(!buf.length)return;const t=buf.join("\\n");buf=[];out.push(<p key={`t-${msgIdx}-${out.length}`} className="wb-msg-text">{linkify(t)}</p>)};const flushTbl=()=>{if(!tbl.length)return;const rows=tbl.map(l=>l.trim().replace(/^\\||\\|$/g,"").split("|").map(c=>c.trim()));tbl=[];const data=rows.filter((_,i)=>!(i===1&&rows[1]&&rows[1].every(c=>/^:?-{2,}:?$/.test(c))));if(!data.length)return;const head=data[0];const body=data.slice(1);out.push(<div key={`tbl-${msgIdx}-${out.length}`} className="wb-msg-table-wrap"><table className="wb-table"><thead><tr>{head.map((c,i)=><th key={i}>{c}</th>)}</tr></thead><tbody>{body.map((r,i)=><tr key={i}>{r.map((c,j)=><td key={j}>{c}</td>)}</tr>)}</tbody></table><button type="button" className="wb-quiet-btn" onClick={()=>exportTableCsv(data)}>导出表格 CSV</button></div>)};lines.forEach(ln=>{if(ln.trim().startsWith("|")){flushText();tbl.push(ln)}else{flushTbl();buf.push(ln)}});flushTbl();flushText()});return out}
function fmtBotCreated(v:any){if(!v)return "—";const t=typeof v==="number"?v*1000:Date.parse(String(v));return isNaN(t)?String(v):new Date(t).toLocaleString()}
function archiveSession(){const s=sessionRef.current;if(archivedSess.includes(s)){setHeadMsg("这个对话已在归档列表里（仅本机）。");return}const n=[...archivedSess,s];e5store.setArchivedSessions(n);setArchivedSess(n);setHeadMsg("对话已归档（仅本机标记，不删除任何记录；恢复见侧栏“已归档对话”）。")}
async function shareSession(){const lines=msgs.map((m:Msg)=>`${m.role==="user"?"我":"贾维斯"}：${m.text}`).join("\\n");const txt=`【Jarvis 对话】${sel?.name||""}\\n${lines}`;try{await navigator.clipboard.writeText(txt);setHeadMsg("对话文本已复制，可粘贴分享（仅本机操作，未接后端分享端点）。")}catch{setHeadMsg("复制未成功，请手动选择复制。")}}
function printSession(){const h=()=>{document.body.classList.remove("wb-print-chat");removeEventListener("afterprint",h)};addEventListener("afterprint",h);document.body.classList.add("wb-print-chat");window.print()}
function toggleDeactivate(id:string){const n=deactivatedIds.includes(id)?deactivatedIds.filter(x=>x!==id):[...deactivatedIds,id];e5store.setDeactivatedBots(n);setDeactivatedIds(n)}
async function deleteMemoryEntry(id:string){if(confirmMemDel!==String(id)){setConfirmMemDel(String(id));return}setConfirmMemDel("");try{await api(`/v1/memory/entries/${encodeURIComponent(id)}`,{method:"DELETE"});setMemory(ms=>ms.filter((e:any)=>String(e.id)!==String(id)))}catch(e:any){setErr(e.message||"删除未成功，请稍后再试。")}}
async function saveProfile(){if(!sel)return;try{await api(`/v1/workbench/bots/${sel.id}`,{method:"PATCH",body:JSON.stringify({job:profileJob.trim(),color:profileColor,shape:profileShape,model_id:profileModel||undefined})});setProfileMsg("画像已保存。");await loadBots()}catch(e:any){setProfileMsg(e.message||"保存未成功，请稍后再试。")}}
async function saveVoiceThreshold(v:number){if(!voiceSettings)return;try{const r=await api("/v1/voice/settings",{method:"PUT",body:JSON.stringify({min_silence_duration_ms:v,interrupt_threshold_ms:voiceSettings.interrupt_threshold_ms})});setVoiceSettings(r);setProfileMsg("语音设置已保存到后端。")}catch(e:any){setProfileMsg(e.message||"保存未成功，请稍后再试。")}}'''
        lines.insert(idx+1,helpers)
        print('OK helpers')
        break
else:
    raise SystemExit('toggleFav line not found')
s='\n'.join(lines)

# 5. botRow deactivated class
rep('className={"wb-bot-row wb-bot"+(b.id===selId?" wb-active":"")+(dragId===b.id?" wb-dragging":"")+(dropKey==="before:"+b.id?" wb-drop-before":"")}',
'className={"wb-bot-row wb-bot"+(b.id===selId?" wb-active":"")+(dragId===b.id?" wb-dragging":"")+(dropKey==="before:"+b.id?" wb-drop-before":"")+(deactivatedIds.includes(b.id)?" wb-bot-deactivated":"")}','botRow-deact')

# 6. rail archived-sessions section after bottom-pinned line
lines=s.split('\n')
for idx,l in enumerate(lines):
    if 'wb-rail-bottom-pinned' in l:
        lines.insert(idx+1,'   {archivedSess.length>0&&<div className="wb-rail-section"><div className="wb-rail-section-head">已归档对话（仅本机）</div>{archivedSess.map((sid:string)=>{const bid=sid.startsWith("workbench-")?sid.slice(10):"";const b=bots.find((x:any)=>x.id===bid);return <div key={sid} className="wb-arch-row"><span className="wb-ellipsis">{b?b.name:sid}</span><button className="wb-quiet-btn" onClick={()=>{if(b)selectBot(b)}}>打开</button><button className="wb-quiet-btn" onClick={()=>{const n=archivedSess.filter(x=>x!==sid);e5store.setArchivedSessions(n);setArchivedSess(n)}}>恢复</button></div>})}</div>}')
        print('OK rail-archived')
        break
else:
    raise SystemExit('bottom-pinned line not found')
s='\n'.join(lines)

# 7. chat head buttons
rep('{showFavOnly?"看全部消息":"只看收藏"}</button>',
'{showFavOnly?"看全部消息":"只看收藏"}</button><button className="wb-quiet-btn" onClick={()=>setNoteOpen(o=>!o)}>{noteOpen?"收起备注":"对话备注"}</button><button className="wb-quiet-btn" onClick={archiveSession}>归档对话</button><button className="wb-quiet-btn" onClick={shareSession}>分享对话</button><button className="wb-quiet-btn" onClick={printSession}>打印对话</button>','head-btns')

# 8. note panel + headMsg after pendingCount notice
rep('{pendingCount>0&&<div className="wb-msg wb-msg-notice" role="status"><p className="wb-msg-text">有 {pendingCount} 项待审批，点右上角“审批”查看处理，任务状态在聊天中提示。</p></div>}',
'''{pendingCount>0&&<div className="wb-msg wb-msg-notice" role="status"><p className="wb-msg-text">有 {pendingCount} 项待审批，点右上角“审批”查看处理，任务状态在聊天中提示。</p></div>}
   {headMsg&&<div className="wb-msg wb-msg-notice" role="status"><p className="wb-msg-text">{headMsg}</p></div>}
   {noteOpen&&<div className="wb-note-panel"><label>对话备注（仅本机）<textarea aria-label="对话备注" value={sessNote} onChange={e=>{setSessNote(e.target.value);e5store.setSessNote(sessionRef.current,e.target.value)}} placeholder="给这次对话写一句备注，只保存在本机…" rows={2}/></label><p className="a3-sub">备注只保存在本机浏览器里，换设备即丢。</p></div>}''','note-panel')

# 9. pinned messages section at chat list top
rep('<div className="wb-chat-list" ref={listRef} aria-live="polite" aria-label="聊天记录">',
'''<div className="wb-chat-list" ref={listRef} aria-live="polite" aria-label="聊天记录">{msgs.filter((m:Msg)=>pinnedMsgIds.includes(msgKey(m))).length>0&&<div className="wb-pinned-msgs"><h3>置顶消息</h3>{msgs.filter((m:Msg)=>pinnedMsgIds.includes(msgKey(m))).map((m,pi)=><div key={pi} className="wb-pinned-msg"><span>{m.role==="user"?"我":"贾维斯"}：{m.text.slice(0,120)}{m.text.length>120?"…":""}</span><button className="wb-quiet-btn" onClick={()=>togglePinMsg(m)}>取消置顶</button></div>)}</div>}''','pinned-section')

# 10. message render: rich text
rep('<p className="wb-msg-text">{chatSearchQ?highlight(maskText(m.text),chatSearchQ):maskText(m.text)}</p>',
'{chatSearchQ?<p className="wb-msg-text">{highlight(maskText(m.text),chatSearchQ)}</p>:renderRichText(maskText(m.text),i)}','rich-text')

# 11. attachment block: zoom / preview / download
rep('{m.attachment&&<p className="wb-attach-chip">附件：<a href={`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`} target="_blank" rel="noreferrer">{m.attachment.name}</a></p>}',
'''{m.attachment&&<div className="wb-attach-chip">附件：{isImgAtt(m.attachment)?<><button type="button" className="wb-quiet-btn" onClick={()=>setImgZoom({src:`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`,name:m.attachment.name})}>放大图片</button><a href={`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`} download={m.attachment.name}>下载图片</a></>:<><button type="button" className="wb-quiet-btn" onClick={()=>openPreview(m.attachment)}>预览文件</button><a href={`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`} download={m.attachment.name}>下载文件</a></>}<a href={`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`} target="_blank" rel="noreferrer">{m.attachment.name}</a></div>}''','attachment')

# 12. message actions: pin / reactions / speak / translate
rep('<button className="wb-quiet-btn" title="收藏仅保存在本机" onClick={()=>toggleFav(m)}>{favIds.includes(msgKey(m))?"★ 已收藏":"☆ 收藏"}</button>',
'''<button className="wb-quiet-btn" title="收藏仅保存在本机" onClick={()=>toggleFav(m)}>{favIds.includes(msgKey(m))?"★ 已收藏":"☆ 收藏"}</button><button className="wb-quiet-btn" title="置顶消息（仅本机）" onClick={()=>togglePinMsg(m)}>{pinnedMsgIds.includes(msgKey(m))?"已置顶":"置顶"}</button>{["👍","❤️","👀"].map(e=><button key={e} className="wb-quiet-btn" aria-pressed={reactions[msgKey(m)]===e} title="表情回应（仅本机）" onClick={()=>toggleReaction(m,e)}>{e}</button>)}{m.role==="bot"&&<button className="wb-quiet-btn" title="朗读（走 POST /v1/voice/speak）" onClick={()=>speakMsg(i,m.text)}>{speakIdx===i?"停止朗读":"朗读"}</button>}<button className="wb-quiet-btn" disabled title="未接入：后端暂无消息翻译端点">翻译</button>''','msg-actions')

# 13. speak error status after quote bar
rep('{quote&&<div className="wb-quote-bar" role="status"><span>引用 {quote.author}：{quote.text.slice(0,80)}{quote.text.length>80?"…":""}</span><button className="wb-quiet-btn" onClick={()=>setQuote(null)}>取消引用</button></div>}',
'''{quote&&<div className="wb-quote-bar" role="status"><span>引用 {quote.author}：{quote.text.slice(0,80)}{quote.text.length>80?"…":""}</span><button className="wb-quiet-btn" onClick={()=>setQuote(null)}>取消引用</button></div>}
   {speakMsg&&<div className="wb-msg wb-msg-notice" role="status"><p className="wb-msg-text">{speakMsg}</p></div>}''','speak-status')

# 14. composer textarea: sendMode + dynamic placeholder + large class
rep('<textarea aria-label="输入消息" value={draft} onChange={e=>onDraftChange(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}}} placeholder="输入你想办的事…"/>',
'''<textarea aria-label="输入消息" className={composerLarge?"wb-composer-large":""} value={draft} onChange={e=>onDraftChange(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"){if(sendMode==="Ctrl+回车发送"){if(e.ctrlKey||e.metaKey){e.preventDefault();send()}}else if(!e.shiftKey){e.preventDefault();send()}}}} placeholder={sel?`给「${sel.name}」发消息…`:"输入你想办的事…"}/>''','composer-textarea')

# 15. send button disabled when deactivated
rep('<button className="wb-send-btn" onClick={send}>发送</button>',
'<button className="wb-send-btn" disabled={!!sel&&deactivatedIds.includes(sel.id)} title={sel&&deactivatedIds.includes(sel.id)?"该 Bot 已停用（仅本机），先取消停用再发消息。":"发送"} onClick={send}>发送</button>','send-deact')

# 16. composer foot: word count + sendMode select + enlarge + voice/video disabled
rep('<span className="wb-composer-hint">按回车发送 · Alt+N 新建 Bot · Ctrl+K 搜索 Bot · 输入 @ 点名切换 Bot</span>',
'''<span className="wb-composer-hint">{sendMode==="Ctrl+回车发送"?"按 Ctrl+回车发送":"按回车发送"} · Shift+回车换行 · Alt+N 新建 Bot · Ctrl+K 搜索 Bot · 输入 @ 点名切换 Bot</span><span className="a3-sub">{draft.length} 字</span><select aria-label="发送方式" value={sendMode} onChange={e=>{setSendMode(e.target.value);e5store.setSendMode(e.target.value)}}><option>回车发送</option><option>Ctrl+回车发送</option></select><button type="button" className="wb-quiet-btn" onClick={()=>{const n=!composerLarge;setComposerLarge(n);e5store.setComposerLarge(n)}}>{composerLarge?"恢复输入框":"放大输入框"}</button><button type="button" className="wb-quiet-btn" disabled title="未接入：后端暂无语音消息发送端点（语音输入见 353）">语音消息</button><button type="button" className="wb-quiet-btn" disabled title="未接入：后端暂无视频消息发送端点">视频消息</button>''','composer-foot')

# 17. modals before annot modal
rep('{annotOpen&&attachPending&&',
'''{imgZoom&&<div className="wb-zoom-backdrop" role="dialog" aria-label="图片放大" onClick={()=>setImgZoom(null)}><img className="wb-zoom-img" src={imgZoom.src} alt={imgZoom.name}/><button type="button" className="wb-quiet-btn" onClick={()=>setImgZoom(null)}>关闭</button></div>}
   {preview&&<div className="wb-zoom-backdrop" role="dialog" aria-label="文件预览"><div className="wb-preview-modal"><h3>预览：{preview.name}</h3>{isImgAtt(preview)?<img className="wb-zoom-img" src={`/v1/files/download?path=${encodeURIComponent(preview.path)}`} alt={preview.name}/>:previewErr?<p role="status">{previewErr}</p>:previewText?<pre className="wb-code"><code>{previewText}</code></pre>:<p role="status">正在加载预览…</p>}<div className="wb-page-actions"><a className="wb-quiet-btn" href={`/v1/files/download?path=${encodeURIComponent(preview.path)}`} download={preview.name}>下载</a><button type="button" className="wb-quiet-btn" onClick={()=>setPreview(null)}>关闭</button></div></div></div>}
   {annotOpen&&attachPending&&''','modals')

open(P,'w',encoding='utf-8').write(s)
print('WROTE',len(s.splitlines()),'lines')
