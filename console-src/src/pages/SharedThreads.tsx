import React from "react";
import SharedThread from "../components/SharedThread";
/* E17 团队工作区控制台：共享话题独立页。
   复用工作台同款 SharedThread 组件（列表 + 详情 + 创建 + 交接 +
   发言，后端 /v1/threads/shared*，见 src/gateway/shared_threads.py），
   不另写第二份话题逻辑；共享话题按设计为团队共享，隔离规则只管
   账号数据，不管已共享的话题。 */
export default function SharedThreads(){return <SharedThread onClose={()=>{location.hash="#/p/workbench"}}/>}
