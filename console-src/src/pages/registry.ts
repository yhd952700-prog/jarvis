import type{ComponentType} from "react";
export interface PageDef{id:string;title:string;loader:()=>Promise<{default:ComponentType}>}
export const PAGES:PageDef[]=[
 {id:"workbench",title:"工作台",loader:()=>import("./Workbench")},
 {id:"settings",title:"设置",loader:()=>import("./Settings")},
 {id:"connections",title:"连接中心",loader:()=>import("./ConnectionsPage")},
 {id:"ops",title:"操作台",loader:()=>import("./OpsPage")},
 {id:"governance",title:"治理面",loader:()=>import("./GovernancePage")},
];
export function navTo(id:string){location.hash=`#/p/${id}`;(window as any).__jarvisNav?.(id)}
