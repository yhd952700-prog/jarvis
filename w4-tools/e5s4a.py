#!/usr/bin/env python3
"""E5 s4a: Approvals.tsx -- 476催办未接入 / 479声音 / 480震动。"""
import sys

P = 'console-src/src/pages/Approvals.tsx'
s = open(P, encoding='utf-8').read()

def rep(old, new, n=1):
    global s
    assert s.count(old) == n, f'count {s.count(old)} != {n}: {old[:80]}'
    s = s.replace(old, new)

# 1) header comment: append E5 sub-batch 4 line (English only, i18n-scan safe).
rep(
"""   475 到期时间展示（fmtRemain，已有；无设置过期端点）。 */""",
"""   475 到期时间展示（fmtRemain，已有；无设置过期端点）。
   E5 sub-batch 4: 476 nudge NOT connected (no nudge endpoint) / 479 sound
   (e5store.approvalSound; WebAudio beep when pending count rises; local only) /
   480 vibrate (e5store.approvalVibrate; navigator.vibrate on pending-count rise;
   local only) / 477 stats, 478 reject reason, 500 rerun already present. */""")

# 2) 479/480 state next to other useState lines.
rep(
""" const[det,setDet]=useState<any>(null);const[detBusy,setDetBusy]=useState("");""",
""" const[det,setDet]=useState<any>(null);const[detBusy,setDetBusy]=useState("");
 const[snd,setSnd]=useState(e5store.approvalSound);const[vib,setVib]=useState(e5store.approvalVibrate);const prevPend=React.useRef<number|null>(null);""")

# 3) 479/480 effect: beep/vibrate when pending count rises (first observation only arms).
rep(
""" const s:any=sum.data;const groups:any[]=(list.data as any)?.groups||[];""",
""" const s:any=sum.data;const groups:any[]=(list.data as any)?.groups||[];
 React.useEffect(()=>{const p=s?.pending??0;if(prevPend.current!=null&&p>prevPend.current){if(snd){try{const AC=(window as any).AudioContext||(window as any).webkitAudioContext;const ac=new AC();const o=ac.createOscillator();const g=ac.createGain();o.connect(g);g.connect(ac.destination);o.frequency.value=880;g.gain.value=0.08;o.start();o.stop(ac.currentTime+0.15);setTimeout(()=>{try{ac.close()}catch{}},300)}catch{}}if(vib){try{if((navigator as any).vibrate)(navigator as any).vibrate(200)}catch{}}}prevPend.current=p},[s?.pending,snd,vib]);""")

# 4) 479/480 UI: reminder row after the top actions row.
rep(
""" <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="apply"} onClick={applyRules}>按常驻规则处理待批</button><button className="wb-quiet-btn" onClick={()=>location.reload()}>刷新</button><span role="status">{msg}</span></div>""",
""" <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy==="apply"} onClick={applyRules}>按常驻规则处理待批</button><button className="wb-quiet-btn" onClick={()=>location.reload()}>刷新</button><span role="status">{msg}</span></div>
 <div className="wb-page-actions" aria-label="审批提醒"><label><input type="checkbox" aria-label="审批声音" checked={snd} onChange={e=>{setSnd(e.target.checked);e5store.setApprovalSound(e.target.checked)}}/>审批声音</label><label><input type="checkbox" aria-label="审批震动" checked={vib} onChange={e=>{setVib(e.target.checked);e5store.setApprovalVibrate(e.target.checked)}}/>审批震动</label><span className="a3-sub">待批数新增时蜂鸣或震动提醒（仅本机）。</span></div>""")

# 5) 476: nudge button (disabled, not connected) in the per-card actions row, after 附件.
rep(
"""<button className="wb-quiet-btn" disabled title="未接入：后端暂无审批附件字段">附件</button></div>""",
"""<button className="wb-quiet-btn" disabled title="未接入：后端暂无审批附件字段">附件</button><button className="wb-quiet-btn" disabled title="未接入：后端暂无审批催办端点">催办</button></div>""")

open(P, 'w', encoding='utf-8').write(s)
print('e5s4a ok')
sys.exit(0)
