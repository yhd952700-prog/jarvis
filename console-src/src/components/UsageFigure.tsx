import {useEffect,useState} from "react";
import {api} from "../lib/api";
/* A6: 常驻用量数字——每 60 秒轮询 GET /v1/usage/summary?days=1（近 1 天窗口）。
   加载 / 失败时显示 "—"；费用为 null 时显示「未知价」，绝不按 0 显示。 */
export default function UsageFigure(){
 const[s,setS]=useState<any>(null);
 useEffect(()=>{let on=true;let t:ReturnType<typeof setInterval>;
  async function load(){try{const d:any=await api("/v1/usage/summary?days=1");if(on)setS(d)}catch{if(on)setS(null)}}
  load();t=setInterval(load,60000);return()=>{on=false;clearInterval(t)}},[]);
 const calls=s&&typeof s.calls==="number"?String(s.calls):"—";
 const cost=s==null?"—":s.cost==null?"未知价":`$${s.cost}`;
 return <div className="wb-usage-figure" role="status" aria-label="近 1 天用量">
  <span className="wb-usage-title">用量（近 1 天）</span>
  <span>调用 {calls}</span><span>费用 {cost}</span>
  <a href="#/p/usage">用量与成本</a>
 </div>}
