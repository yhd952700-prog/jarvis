import {useEffect,useState} from "react";
import {api} from "../lib/api";
/* B15: 主机健康条——每 30 秒轮询 GET /v1/system/health（FULLMARKS Step2 E8
   定版数据源：该端点恰好七字段，cpu_percent / memory_percent /
   disk_used_percent / disk_free_gb / gateway_status / gateway_port /
   uptime_seconds。/v1/metrics 仍是可观测端点，但健康栏不取它。
   测量不可用时后端回 -1.0（哨兵值），栏内显示 "—"；端点失败时全 "—"
   +「健康检查未就绪」，绝不伪造数值、绝不把 -1% 当真值。 */
type Health={cpu_percent?:number|null;memory_percent?:number|null;disk_used_percent?:number|null;disk_free_gb?:number|null;gateway_status?:string;gateway_port?:number|null;uptime_seconds?:number|null};
function pct(v:any){return typeof v==="number"&&isFinite(v)&&v>=0?`${Math.round(v)}%`:"—"}
export default function HealthBar(){
 const[h,setH]=useState<Health|null>(null);const[ready,setReady]=useState(false);
 useEffect(()=>{let on=true;let t:ReturnType<typeof setInterval>;
  async function load(){try{const d:any=await api("/v1/system/health");if(on){setH(d||null);setReady(true)}}catch{if(on){setH(null);setReady(false)}}}
  load();t=setInterval(load,30000);return()=>{on=false;clearInterval(t)}},[]);
 return <div className="wb-health-bar" role="status" aria-label="主机健康">
  <span className="wb-health-title">主机健康</span>
  {ready&&h?<><span>CPU {pct(h.cpu_percent)}</span><span>内存 {pct(h.memory_percent)}</span><span>磁盘 {pct(h.disk_used_percent)}</span><span>网关 {h.gateway_status==="ok"?"正常":h.gateway_status==="degraded"?"降级":"—"}</span></>:<><span>CPU —</span><span>内存 —</span><span>磁盘 —</span><span>网关 —</span><span className="a3-sub">健康检查未就绪</span></>}
 </div>}
