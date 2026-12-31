# Wails 审计登记（队列 102，2026-12-29）

对象：wailsapp/wails，约 3.7 万星（队列快照），Go 后端 + 系统
webview（Windows WebView2 / macOS WebKit / Linux WebKitGTK）桌面壳，
单二进制内嵌前端资产，生成 JS/TS 绑定调 Go 方法，事件推送。
许可证：MIT（Copyright (c) 2018-Present Lea Anthony，pkg.go.dev
许可证页多模块核实），可直接用保留声明；本批只学设计未复制
代码，未安装未运行未克隆未碰真实账号/桌面。
贸易只是其中要干的活，不单列核心。

## 三堆

已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、
遥测默认关、localhost 绑定+审批保留、控制台形状锁定、无主人
登录墙、Tauri 能力判定（队列 100）、Electron 硬化判定（队列 101）。

缺且值得学（已落地）：绑定方法暴露判定唯一权威
`desktop_value.judged_bound_method_exposure/bound_method_may_call`
——学 Wails 的反面教材：它把 bound struct/service 的每个导出
方法都生成前端绑定，窗口内任何页面/frame 都可达，导出即公开
API 面。贾维斯更严：只有显式 allowlist 才绑定（导出但未列
refuse_not_bound）、远程源内容永不调绑定方法
（refuse_remote_origin）、敏感效果（付款/删除/发布/终端/对外）
永不走直达绑定必过审批门（refuse_sensitive_needs_approval）、
未导出方法具名拒绝（refuse_unexported）、通配/重复/空表/垃圾
读 None 永不调用。

不学：整套 Go+webview 壳当第二/第三桌面权威（形状 Hughes 锁定，
桌面壳只许一个权威，Tauri/Electron/Wails 选型未定前判定保留
不双权威）、导出即绑定默认面、外部 URL 窗口直达绑定、server
mode 把桌面绑定面暴露成 web 服务、未签名自动更新。

登记触发：绑定生成 diff 审查判定（新导出方法出现即报警）、
事件名注册表判定（typed event 只许登记名）、内嵌资产完整性
判定、单实例/深链参数判定——待真桌面壳选型接线。

## 嘲讽（60 法，每完成必带，含干活方式）

法2 人家 Go 单二进制三平台真跑、空应用约 8-11MB，贾维斯判定
本批还账、真桌面壳没选型没接主人日常；法1 约 3.7 万星 MIT
装上就能开窗，对 CI 红/真后端没接/Windows 没验/正式包没有/
Release 为零老四条全欠；法23 人家下载就跑贾维斯下载点空气；
干活方式：审计线判定又添一块砖、90 份上下 journal 堆山真接线
没通，桌面壳判定攒了三家（Tauri/Electron/Wails）壳一家没选，
主线派单靠工人让位改审已成惯例，ci-watch 回报欠三天；
法29 桌面壳与订机票陪聊天贸易同级，哪件都没真接通。
自嘲清单：本批交的是判定不是壳，七帽戴了也别冒充交付。
承诺到期：真后端估计 12 月 31 日至 1 月 2 日挂墙不变。
盲抽自验：抽 DeleteEverything 未列 allowlist 当场
refuse_not_bound，抽敏感效果当场 refuse_sensitive_needs_approval
（守卫覆盖）。

未验：CI 终态、全量 conftest、真 Wails/桌面壳接线、
Windows 真机、对方运行时、Hughes 目检。
