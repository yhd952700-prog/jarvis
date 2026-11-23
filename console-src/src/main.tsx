import React from "react";import {createRoot} from "react-dom/client";import {PAGES} from "./pages/registry";import "./styles.css";
declare global{interface Window{__jarvisNav?:(id:string)=>void}}
function App(){const [id,setId]=React.useState(()=>location.hash.replace("#/p/","")||"Overview");const [C,setC]=React.useState<React.ComponentType|null>(null);
 React.useEffect(()=>{window.__jarvisNav=(n:string)=>{location.hash="#/p/"+n};const on=()=>setId(location.hash.replace("#/p/","")||"Overview");addEventListener("hashchange",on);return()=>removeEventListener("hashchange",on)},[]);
 React.useEffect(()=>{const e=PAGES.find(p=>p.id===id)||PAGES[0];e.load().then(m=>setC(()=>m.default))},[id]);
 return <main className="wb-page-host"><nav>{PAGES.map(p=><a key={p.id} href={"#/p/"+p.id}>{p.title}</a>)}</nav>{C?<C/>:<div className="wb-empty" role="status">正在加载…</div>}</main>}
createRoot(document.getElementById("root")!).render(<App/>);
