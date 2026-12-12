import React from "react";
import {api} from "../lib/api";
import {PAGES} from "../pages/registry";
import {e6store} from "../lib/e6store";
/* E6 子批 2：576 搜索框常驻 / 577 搜索建议 / 578 搜索筛选 / 579 搜索历史 /
   580 搜索收藏 / 581 高级搜索 / 582 搜索结果预览 / 583 搜索跳转 /
   584 搜索快捷键 / 585 搜索不到。后端：/v1/workbench/bots?q=、
   /v1/sessions/search、/v1/files/search、/v1/memory/search；页面为本机注册表。 */
interface Hit{type:string;title:string;snippet:string;href:string}
const TYPES=[["page","页面"],["bot","助手"],["session","会话"],["file","文件"],["memory","记忆"]] as const;
function pick(o:any,keys:string[]):string{for(const k of keys){if(o&&typeof o[k]==="string"&&o[k])return o[k]}return ""}
function norm(type:string,rows:any[],href:string):Hit[]{
 return (rows||[]).slice(0,20).map((r:any)=>({
  type,
  title:pick(r,["title","name","path","session_id","id","key"])||"（无标题）",
  snippet:pick(r,["snippet","text","content","summary","description","last_message"]).slice(0,240),
  href}))}
export default function GlobalSearch(){
 const[q,setQ]=React.useState("");
 const[open,setOpen]=React.useState(false);
 const[busy,setBusy]=React.useState(false);
 const[hits,setHits]=React.useState<Hit[]|null>(null);
 const[preview,setPreview]=React.useState<Hit|null>(null);
 const[types,setTypes]=React.useState<Record<string,boolean>>({page:true,bot:true,session:true,file:true,memory:true});
 const[advanced,setAdvanced]=React.useState(false);
 const[exact,setExact]=React.useState(false);
 const[limit,setLimit]=React.useState(10);
 const[history,setHistory]=React.useState(()=>e6store.searchHistory());
 const[favorites,setFavorites]=React.useState(()=>e6store.searchFavorites());
 const[msg,setMsg]=React.useState("");
 const inputRef=React.useRef<HTMLInputElement|null>(null);
 React.useEffect(()=>{
  const onKey=(e:KeyboardEvent)=>{
   if(!e6store.shortcutsEnabled)return;
   if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()===e6store.searchShortcut){
    e.preventDefault();setOpen(true);inputRef.current?.focus();inputRef.current?.select()}};
  addEventListener("keydown",onKey);return()=>removeEventListener("keydown",onKey)},[]);
 const suggestions=q.trim()?PAGES.filter(p=>p.title.includes(q.trim())).map(p=>p.title):[];
 async function runSearch(raw?:string){
  const query=(raw??q).trim();if(!query){setMsg("请先输入搜索词。");return}
  setQ(query);setBusy(true);setOpen(true);setMsg("");
  e6store.pushSearchHistory(query);setHistory(e6store.searchHistory());
  const out:Hit[]=[];const errs:string[]=[];
  const match=(s:string)=>exact?s.includes(query):s.toLowerCase().includes(query.toLowerCase());
  if(types.page)out.push(...PAGES.filter(p=>match(p.title)).map(p=>({type:"page",title:p.title,snippet:"控制台页面",href:`#/p/${p.id}`})));
  const jobs:Promise<void>[]=[];
  if(types.bot)jobs.push(api("/v1/workbench/bots?q="+encodeURIComponent(query)).then((d:any)=>{
   out.push(...norm("bot",(d.bots||[]).filter((b:any)=>match(String(b.name||""))),"#/p/workbench"))}).catch(()=>{errs.push("助手")}));
  if(types.session)jobs.push(api(`/v1/sessions/search?q=${encodeURIComponent(query)}&limit=${limit}`).then((d:any)=>{
   out.push(...norm("session",d.results||d.items||[],"#/p/workbench"))}).catch(()=>{errs.push("会话")}));
  if(types.file)jobs.push(api(`/v1/files/search?q=${encodeURIComponent(query)}&limit=${limit}`).then((d:any)=>{
   out.push(...norm("file",d.results||d.items||d.files||[],"#/p/Files"))}).catch(()=>{errs.push("文件")}));
  if(types.memory)jobs.push(api(`/v1/memory/search?q=${encodeURIComponent(query)}&limit=${Math.min(limit,20)}`).then((d:any)=>{
   out.push(...norm("memory",d.results||[],"#/p/Memory"))}).catch(()=>{errs.push("记忆")}));
  await Promise.all(jobs);
  const filtered=exact?out.filter(h=>h.title.includes(query)||h.snippet.includes(query)):out;
  setHits(filtered);setPreview(filtered[0]||null);setBusy(false);
  setMsg(errs.length?`以下来源这次没查成（不是没结果）：${errs.join("、")}。`:"");
 }
 function jump(h:Hit){setOpen(false);location.hash=h.href;setMsg("已跳转到「"+h.title+"」。")}
 const fav=q.trim()&&favorites.includes(q.trim());
 return <div className="wb-global-search" role="search" aria-label="全局搜索（576）">
  <label className="wb-global-search-box">全局搜索
   <input ref={inputRef} aria-label="全局搜索框" value={q} placeholder="搜索页面、助手、会话、文件、记忆"
    onFocus={()=>setOpen(true)} onChange={e=>{setQ(e.target.value);setOpen(true)}}
    onKeyDown={e=>{if(e.key==="Enter")runSearch();if(e.key==="Escape")setOpen(false)}}/></label>
  <button type="button" className="wb-primary-btn" disabled={busy} onClick={()=>runSearch()}>{busy?"搜索中…":"搜索"}</button>
  <button type="button" className="wb-quiet-btn" aria-label="收藏当前搜索（580）" disabled={!q.trim()}
   onClick={()=>{e6store.toggleSearchFavorite(q.trim());setFavorites(e6store.searchFavorites());setMsg(fav?"已取消收藏此搜索。":"已收藏此搜索（仅本机）。")}}>{fav?"取消收藏":"收藏搜索"}</button>
  <span className="a3-sub">快捷键 Ctrl/⌘+{e6store.searchShortcut.toUpperCase()}（584）</span>
  {open&&<div className="wb-global-search-panel">
   <div className="a3-row" aria-label="搜索筛选（578）">{TYPES.map(([k,label])=><label key={k}>
    <input type="checkbox" aria-label={"搜索"+label} checked={types[k]} onChange={e=>setTypes({...types,[k]:e.target.checked})}/> {label}</label>)}
    <label><input type="checkbox" aria-label="高级搜索（581）" checked={advanced} onChange={e=>setAdvanced(e.target.checked)}/> 高级搜索（581）</label></div>
   {advanced&&<div className="a3-row" aria-label="高级搜索选项">
    <label><input type="checkbox" aria-label="精确匹配" checked={exact} onChange={e=>setExact(e.target.checked)}/> 精确匹配（大小写与原文一致）</label>
    <label>每类最多条数<select aria-label="每类最多条数" value={limit} onChange={e=>setLimit(Number(e.target.value))}>
     <option value={5}>5</option><option value={10}>10</option><option value={20}>20</option></select></label></div>}
   {suggestions.length>0&&<div aria-label="搜索建议（577）"><span className="a3-sub">搜索建议：</span>
    {suggestions.map(s=><button key={s} type="button" className="wb-quiet-btn" onClick={()=>runSearch(s)}>{s}</button>)}</div>}
   {history.length>0&&<div aria-label="搜索历史（579）"><span className="a3-sub">搜索历史（仅本机）：</span>
    {history.slice(0,8).map(s=><button key={s} type="button" className="wb-quiet-btn" onClick={()=>runSearch(s)}>{s}</button>)}
    <button type="button" className="wb-quiet-btn" onClick={()=>{e6store.clearSearchHistory();setHistory([])}}>清空历史</button></div>}
   {favorites.length>0&&<div aria-label="搜索收藏（580）"><span className="a3-sub">搜索收藏（仅本机）：</span>
    {favorites.map(s=><button key={s} type="button" className="wb-quiet-btn" onClick={()=>runSearch(s)}>{s}</button>)}</div>}
   {msg&&<p role="status">{msg}</p>}
   {hits!==null&&hits.length===0&&!busy&&<div role="status" aria-label="搜索不到（585）">
    <p>没有找到「{q}」相关结果。可以换个关键词、放宽筛选（勾选更多来源）、关闭精确匹配，或看看上面的搜索历史与收藏。</p>
    <button type="button" className="wb-quiet-btn" onClick={()=>{setQ("");setHits(null);inputRef.current?.focus()}}>清空搜索</button></div>}
   {hits!==null&&hits.length>0&&<div className="wb-search-results">
    <ul aria-label="搜索结果">{hits.map((h,i)=><li key={i}>
     <button type="button" className="wb-quiet-btn" aria-label={"预览 "+h.title} onClick={()=>setPreview(h)}>
      [{TYPES.find(t=>t[0]===h.type)?.[1]||h.type}] {h.title}</button>
     <button type="button" className="wb-quiet-btn" aria-label={"跳转到 "+h.title} onClick={()=>jump(h)}>跳转（583）</button>
    </li>)}</ul>
    {preview&&<div className="wb-search-preview" aria-label="搜索结果预览（582）">
     <h3>{preview.title}</h3><p>{preview.snippet||"（无预览文本）"}</p>
     <button type="button" className="wb-primary-btn" onClick={()=>jump(preview)}>打开</button></div>}
   </div>}
   <button type="button" className="wb-quiet-btn" onClick={()=>setOpen(false)}>收起搜索面板</button>
  </div>}
 </div>}
