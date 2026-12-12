"""E5 s2 附件芯片丢失修复：loadHistory(0) 整表替换时 mapHistory 丢 attachment，
导致 440/441/442 芯片在历史重载（迟到/重试的 loadHistory(0)、切 Bot、刷新）后消失。
修法（仅本机，沿用 e5store 口径）：发送时把附件 {name,path} 按消息键存本地；
loadHistory 后按剥离「（附件：…）」后缀的消息键回填，并与内存中现有的乐观消息合并。
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WB = ROOT / "console-src/src/pages/Workbench.tsx"
E5 = ROOT / "console-src/src/lib/e5store.ts"

def patch(path, old, new, expect=1):
    t = path.read_text()
    n = t.count(old)
    assert n == expect, f"{path.name}: anchor count {n} != {expect} :: {old[:80]!r}"
    path.write_text(t.replace(old, new))
    print(f"OK {path.name}: {old[:60]!r} -> applied")

# 1. e5store：附件元数据（仅本机，按会话存，键 = msgKey(乐观消息文本)）
patch(E5,
  '  setReactions(sessionId: string, v: Record<string, string>) { write(`chat.reactions.${sessionId}`, v); },',
  '  setReactions(sessionId: string, v: Record<string, string>) { write(`chat.reactions.${sessionId}`, v); },\n'
  '  /* ---- 附件（440-442）：服务端历史无附件字段，附件 {name,path} 只存本机，\n'
  '     loadHistory 后按消息键回填；键用乐观消息文本（服务端存的文本另带「（附件：名）」后缀）。 */\n'
  '  msgAtts(sessionId: string): Record<string, { name: string; path: string }> { return read(`chat.attach.${sessionId}`, {} as Record<string, { name: string; path: string }>); },\n'
  '  setMsgAtt(sessionId: string, key: string, att: { name: string; path: string }) { const m = e5store.msgAtts(sessionId); m[key] = att; write(`chat.attach.${sessionId}`, m); },')

# 2. Workbench：回填 + 合并 helper（放 msgKey 之后）
patch(WB,
  'function msgKey(m:Msg){return `${m.role||""}:${m.text||""}`}',
  'function msgKey(m:Msg){return `${m.role||""}:${m.text||""}`}\n'
  ' /* E5 s2 附件修复：服务端历史文本 = 乐观文本 + "\\n（附件：名）" 后缀，剥离后缀后按 msgKey 查本机附件表。 */\n'
  ' function stripAttSuffix(t:string){return t.replace(/\\n（附件：[^）]*）$/,"")}\n'
  ' function rehydrateAtts(h:Msg[],session:string){const st=e5store.msgAtts(session);return h.map(m=>{if(m.role!=="user"||m.attachment)return m;const a=st[msgKey({role:m.role,text:stripAttSuffix(m.text)})];return a?{...m,attachment:a}:m})}\n'
  ' function mergePrevAtts(h:Msg[],prev:Msg[]){return h.map(m=>{if(m.role!=="user"||m.attachment)return m;const p=prev.find(x=>x.role==="user"&&x.attachment&&stripAttSuffix(m.text)===x.text);return p&&p.attachment?{...m,attachment:p.attachment}:m})}')

# 3. sendNow：发送时存附件元数据（乐观文本作键，注释放后、setMsgs 前）
patch(WB,
  'setDraft("");setAttachPending(null);setMsgs(m=>[...m,{role:"user",text,attachment:att||undefined,...msgNow()}]);',
  'if(att)e5store.setMsgAtt(sess,msgKey({role:"user",text}),att);setDraft("");setAttachPending(null);setMsgs(m=>[...m,{role:"user",text,attachment:att||undefined,...msgNow()}]);')

# 4. loadHistory offset 0：整表替换改为回填 + 与内存乐观消息合并
patch(WB,
  'if(offset===0){setMsgs(h);st.offset=h.length;recoverInflight(sess,h);',
  'if(offset===0){const rh=rehydrateAtts(h,sess);setMsgs(prev=>mergePrevAtts(rh,prev));st.offset=rh.length;recoverInflight(sess,rh);')

# 5. loadHistory offset>0（加载更早）：旧消息同样回填
patch(WB,
  '}else{setMsgs(m=>[...h,...m]);st.offset+=h.length;',
  '}else{setMsgs(m=>[...rehydrateAtts(h,sess),...m]);st.offset+=h.length;')

# 6. recoverInflight：中断恢复补回的 user 消息也带回附件
patch(WB,
  'if(!lastUserIdx||!sameUser)extra.push({role:"user",text:rec.text,...msgNow()});',
  'if(!lastUserIdx||!sameUser)extra.push({role:"user",text:rec.text,attachment:e5store.msgAtts(session)[msgKey({role:"user",text:rec.text})],...msgNow()});')

print("ALL PATCHES APPLIED")
