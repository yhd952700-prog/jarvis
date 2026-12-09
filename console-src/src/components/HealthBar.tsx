import {useEffect,useState} from "react";
import {api} from "../lib/api";
/* B15: 主机健康条——每 30 秒轮询 GET /v1/metrics（FULLMARKS Phase 4：
   与 /v1/system/health 同口径、需鉴权；健康栏的每一项都取自该端点的
   真实字段，取不到时显示 "—" +「健康检查未就绪」，绝不伪造数值。
   字段映射（冻结于 OpenAPI MetricsResponse）：
   CPU ← host.cpu_percent；内存 ← host.memory_percent；
   磁盘 ← disk.used_percent；网关 ← gateway.status。 */
type Metrics={host?:{cpu_percent?:number|null;memory_percent?:number|null};disk?:{used_percent?:number|null};gateway?:{status?:string}};
function pct(v:any){return typeof v==="number"&&isFinite(v)?`${Math.round(v)}%`:"—"}
export default function HealthBar(){
 const[h,setH]=useState<Metrics|null>(null);const[ready,setReady]=useState(false);
 useEffect(()=>{let on=true;let t:ReturnType<typeof setInterval>;
  async function load(){try{const d:any=await api("/v1/metrics");if(on){setH(d||null);setReady(true)}}catch{if(on){setH(null);setReady(false)}}}
  load();t=setInterval(load,30000);return()=>{on=false;clearInterval(t)}},[]);
 return <div className="wb-health-bar" role="status" aria-label="主机健康">
  <span className="wb-health-title">主机健康</span>
  {ready&&h?<><span>CPU {pct(h.host?.cpu_percent)}</span><span>内存 {pct(h.host?.memory_percent)}</span><span>磁盘 {pct(h.disk?.used_percent)}</span><span>网关 {h.gateway?.status==="ok"?"正常":h.gateway?.status==="degraded"?"降级":"—"}</span></>:<><span>CPU —</span><span>内存 —</span><span>磁盘 —</span><span>网关 —</span><span className="a3-sub">健康检查未就绪</span></>}
 </div>}
