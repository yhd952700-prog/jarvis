import {useEffect,useRef,useState} from "react";
import {api} from "../api";
import {e5store} from "../lib/e5store";

/* A8 实时电脑视图（v1.0 诚实口径）：本机真实执行日志，不是远程桌面/
   屏幕共享。Bot 运行时每 3 秒轮询 GET /v1/ops/bots/{bot_id}/observe，
   把后端 recent_activity 渲染为终端式执行日志；空闲时只显示
   「当前没有正在执行的任务」，绝不编造活动。回放走操作台的
   GET /v1/ops/replay/{taskId}（只读）。
   E5 子批 4：481 全屏（容器 requestFullscreen，本机）/ 482 缩放
   （e5store.computerZoom，CSS zoom 75–150%，本机记忆）。 */

type Activity={event_type?:string;outcome?:string;timestamp?:number|string;correlation_id?:string};
type Observe={bot_id?:string;mode?:string;state?:string|null;current_item_id?:string|null;taken_over?:boolean;dispatch_blocked?:boolean;recent_activity?:Activity[]};

function fmtTime(ts:number|string|undefined):string{
 if(ts==null)return "";
 const t=typeof ts==="number"?ts*1000:Date.parse(String(ts));
 if(isNaN(t))return "";
 return new Date(t).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit",second:"2-digit"});
}

function stateLabel(d:Observe):string{
 if(d.taken_over)return "已接管";
 if(d.state==="paused")return "已暂停";
 if(d.state==="running"||d.current_item_id)return "工作中";
 if(d.state)return String(d.state);
 return "空闲";
}

export default function LiveComputer({botId,botName}:{botId:string;botName?:string}){
 const[data,setData]=useState<Observe|null>(null);
 const[err,setErr]=useState("");
 const[refreshTick,setRefreshTick]=useState(0);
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
 }
 async function load(){
  try{const d:any=await api(`/v1/ops/bots/${encodeURIComponent(botId)}/observe`);setData(d);setErr("")}
  catch(e:any){setErr(e?.message||"没能加载执行状态。")}
 }
 useEffect(()=>{setData(null);setErr("");load()},[botId,refreshTick]);
 const running=!!data&&(data.state==="running"||!!data.current_item_id);
 useEffect(()=>{
  if(!running)return;
  const timer=window.setInterval(load,3000);
  return ()=>window.clearInterval(timer);
 },[running,botId]);
 const taskId=data?.current_item_id||data?.recent_activity?.[0]?.correlation_id||null;
 const lines=(data?.recent_activity||[]).slice(0,20);
 return <div ref={boxRef} className="wb-live-computer">
  <p className="a3-sub">Bot 的电脑就是这台本机：本地真实执行，不走云端电脑直播。下面是本机执行日志的实时视图。</p>
  <div className="wb-page-actions"><button type="button" className="wb-quiet-btn" onClick={goFull}>全屏</button><label>缩放<select aria-label="电脑缩放" value={zoom} onChange={e=>{const v=Number(e.target.value);setZoom(v);e5store.setComputerZoom(v)}}><option value={75}>75%</option><option value={100}>100%</option><option value={125}>125%</option><option value={150}>150%</option></select></label>{fsMsg&&<span role="status">{fsMsg}</span>}</div>
  {err&&<div className="wb-notice" role="alert">{err}</div>}
  {data&&<p className="a3-sub">{botName||data.bot_id} · {stateLabel(data)}{data.taken_over?" · 暂停派活":""}</p>}
  {!data&&!err&&<p className="a3-sub">正在加载执行状态…</p>}
  {data&&!running&&<div className="wb-notice"><p>当前没有正在执行的任务</p><button type="button" className="wb-quiet-btn" onClick={()=>setRefreshTick(t=>t+1)}>刷新</button></div>}
  {data&&running&&<div className="wb-terminal" role="log" aria-label="实时执行日志" style={{zoom:`${zoom}%`}}>
   <div className="wb-terminal-line wb-terminal-current">当前动作：{data.current_item_id?`任务 ${data.current_item_id}`:data.state||"工作中"}</div>
   {lines.length===0?<div className="wb-terminal-line">暂无执行步骤记录。</div>:lines.map((a,i)=><div key={i} className="wb-terminal-line"><span className="wb-terminal-time">{fmtTime(a.timestamp)}</span> {a.event_type||"步骤"}{a.outcome?` — ${a.outcome}`:""}{a.correlation_id?`（${a.correlation_id}）`:""}</div>)}
  </div>}
  {taskId&&<p className="a3-sub"><a href="#/p/ops">回放任务 {taskId}</a>（在操作台 → 旁观与回放 → 回放，只读）</p>}
 </div>;
}
