#!/usr/bin/env python3
"""E5 s4b: LiveComputer.tsx -- 481全屏 / 482缩放（本机能力）。"""
import sys

P = 'console-src/src/components/LiveComputer.tsx'
s = open(P, encoding='utf-8').read()

def rep(old, new, n=1):
    global s
    assert s.count(old) == n, f'count {s.count(old)} != {n}: {old[:80]}'
    s = s.replace(old, new)

# 1) imports: useRef + e5store.
rep(
"""import {useEffect,useState} from "react";
import {api} from "../api";""",
"""import {useEffect,useRef,useState} from "react";
import {api} from "../api";
import {e5store} from "../lib/e5store";""")

# 2) header comment: append E5 sub-batch 4 line.
rep(
"""   GET /v1/ops/replay/{taskId}（只读）。 */""",
"""   GET /v1/ops/replay/{taskId}（只读）。
   E5 子批 4：481 全屏（容器 requestFullscreen，本机）/ 482 缩放
   （e5store.computerZoom，CSS zoom 75–150%，本机记忆）。 */""")

# 3) state + fullscreen handler.
rep(
""" const[refreshTick,setRefreshTick]=useState(0);""",
""" const[refreshTick,setRefreshTick]=useState(0);
 const[zoom,setZoom]=useState(e5store.computerZoom);
 const[fsMsg,setFsMsg]=useState("");
 const boxRef=useRef<HTMLDivElement|null>(null);
 async function goFull(){
  try{
   const el=boxRef.current;
   if(!el){setFsMsg("全屏不可用：容器未就绪。");return}
   if(document.fullscreenElement){await document.exitFullscreen()}
   else{await el.requestFullscreen()}
   setFsMsg("");
  }catch(e:any){setFsMsg("全屏未成功：浏览器拒绝或本机不支持。")}
 }""")

# 4) root div gets the ref; controls row after the intro paragraph.
rep(
""" return <div className="wb-live-computer">
  <p className="a3-sub">Bot 的电脑就是这台本机：本地真实执行，不走云端电脑直播。下面是本机执行日志的实时视图。</p>""",
""" return <div ref={boxRef} className="wb-live-computer">
  <p className="a3-sub">Bot 的电脑就是这台本机：本地真实执行，不走云端电脑直播。下面是本机执行日志的实时视图。</p>
  <div className="wb-page-actions"><button type="button" className="wb-quiet-btn" onClick={goFull}>全屏</button><label>缩放<select aria-label="电脑缩放" value={zoom} onChange={e=>{const v=Number(e.target.value);setZoom(v);e5store.setComputerZoom(v)}}><option value={75}>75%</option><option value={100}>100%</option><option value={125}>125%</option><option value={150}>150%</option></select></label>{fsMsg&&<span role="status">{fsMsg}</span>}</div>""")

# 5) zoom applies to the terminal log view.
rep(
"""  {data&&running&&<div className="wb-terminal" role="log" aria-label="实时执行日志">""",
"""  {data&&running&&<div className="wb-terminal" role="log" aria-label="实时执行日志" style={{zoom:`${zoom}%`}}>""")

open(P, 'w', encoding='utf-8').write(s)
print('e5s4b ok')
sys.exit(0)
