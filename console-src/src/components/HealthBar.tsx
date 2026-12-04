import {useEffect,useState} from "react";
import {api} from "../lib/api";
/* B15: 主机健康条——每 30 秒轮询 GET /v1/system/health。
   端点未就绪（404 / 失败）时只显示 "—" +「健康检查未就绪」，绝不伪造数值。 */
type Health={cpu_percent?:number;memory_percent?:number;disk_used_percent?:number;disk_free_gb?:number;gateway_status?:string;gateway_port?:number;uptime_seconds?:number};
function pct(v:any){return typeof v==="number"&&isFinite(v)?`${Math.round(v)}%`:"—"}
export default function HealthBar(){
 const[h,setH]=useState<Health|null>(null);const[ready,setReady]=useState(false);
 useEffect(()=>{let on=true;let t:ReturnType<typeof setInterval>;
  async function load(){try{const d:any=await api("/v1/system/health");if(on){setH(d||null);setReady(true)}}catch{if(on){setH(null);setReady(false)}}}
  load();t=setInterval(load,30000);return()=>{on=false;clearInterval(t)}},[]);
 return <div className="wb-health-bar" role="status" aria-label="主机健康">
  <span className="wb-health-title">主机健康</span>
  {ready&&h?<><span>CPU {pct(h.cpu_percent)}</span><span>内存 {pct(h.memory_percent)}</span><span>磁盘 {pct(h.disk_used_percent)}</span><span>网关 {h.gateway_status==="ok"?"正常":h.gateway_status==="degraded"?"降级":"—"}</span></>:<><span>CPU —</span><span>内存 —</span><span>磁盘 —</span><span>网关 —</span><span className="a3-sub">健康检查未就绪</span></>}
 </div>}
