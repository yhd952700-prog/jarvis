import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions} from "../lib/ui";
const GET=['/v1/reminders', '/v1/reminders/pending']; const ACTS:[string,string,string][]=[['新建提醒', 'POST', '/v1/reminders'], ['查看投递记录', 'GET', '/v1/reminders/deliveries']];
export default function Reminders(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-reminders" data-page="Reminders"><h1>提醒</h1><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
