import type{ComponentType} from "react";
export interface PageDef{id:string;title:string;loader:()=>Promise<{default:ComponentType}>}
export const PAGES:PageDef[]=[
 {id:"workbench",title:"工作台",loader:()=>import("./Workbench")},
 {id:"settings",title:"设置",loader:()=>import("./Settings")},
];
export function navTo(id:string){location.hash=`#/p/${id}`;(window as any).__jarvisNav?.(id)}
