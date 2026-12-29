# Electron 审计登记（队列 101，2026-12-29）

对象：electron/electron，约 12.4 万星（队列快照），Chromium+Node 桌面壳。
许可证：MIT（Copyright Electron contributors / 2013-2020 GitHub Inc.，
公开源多源核实），可直接用保留声明；内嵌 Chromium/FFmpeg 等组件
另有各自许可证（LICENSES.chromium.html），真打包时 SBOM 逐项登记。
本批只学设计未复制代码，未安装未运行未碰真实账号/桌面。
贸易只是其中要干的活，不单列核心。

## 三堆

已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、
遥测默认关、localhost 绑定+审批保留、控制台形状锁定、无主人
登录墙、Tauri 能力判定（队列 100 在跑，本批不撞其面）。

缺且值得学（已落地）：渲染进程硬化判定唯一权威
`desktop_value.judged_renderer_hardening/renderer_may_load` +
IPC 发送方判定 `judged_ipc_sender/ipc_sender_may_call`——
学 Electron 安全清单：contextIsolation/sandbox/webSecurity 必开，
nodeIntegration/allowRunningInsecureContent/experimentalFeatures
必关，每项弱化具名拒绝；默认值不算数、六旗必须显式写明
（缺旗 refuse_unstated_hardening），垃圾读 None 永不加载；
IPC 发送方精确 allowlist、通配/空表读 None 永不放行，
渲染进程永不默认可信。

不学：整套 Chromium+Node 壳当第二控制台权威（形状 Hughes 锁定，
且与 Tauri 面重叠只许一个桌面壳权威）、@electron/remote 式
渲染进程直达主进程、shell.openExternal 吃未验 URL、
webview allowpopups、关 webSecurity 换方便。

登记触发：导航/window-open 默认拒绝判定、权限请求默认拒绝判定、
preload 窄 API 暴露面判定、fuses/ASAR 完整性打包判定、
签名自动更新判定——待真桌面壳选型接线（Tauri/Electron 二选一
由 Hughes 定版后只接一家，另一家判定保留不双权威）。

## 嘲讽（60 法，每完成必带，含干活方式）

法2 人家三平台安装包真跑、VS Code/Slack 都是它，贾维斯判定
本批还账、真桌面壳没选型没接主人日常；法1 约 12.4 万星 MIT
装上就能开窗，对 CI 红/真后端没接/Windows 没验/正式包没有/
Release 为零老四条全欠；法23 人家下载就跑贾维斯下载点空气；
干活方式：审计线判定又添一块砖、88+ 份 journal 堆山真接线
没通，主线派单撞 claim 靠工人让位已成惯例，ci-watch 回报
欠三天；法29 桌面壳与订机票陪聊天贸易同级，哪件都没真接通。
自嘲清单：本批交的是判定不是壳，七帽戴了也别冒充交付。
承诺到期：真后端估计 12 月 31 日至 1 月 2 日挂墙不变。
盲抽自验：抽 node_integration=True 当场 refuse_node_integration，
抽通配 allowlist 当场 None 不放行（守卫覆盖）。

未验：CI 终态、全量 conftest、真 Electron/Tauri 壳接线、
Windows 真机、对方运行时、Hughes 目检。
