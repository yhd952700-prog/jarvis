# Flutter 审计登记（队列 103，2026-12-29）

对象：flutter/flutter，约 18 万星（队列快照，公开源约 18.2 万），
Google 跨平台 UI 工具包，一套 Dart 代码出 iOS/Android/Web/桌面。
许可证：BSD-3-Clause（Copyright 2014 The Flutter Authors，公开源
核实，含专利授权段与第四方声明），可直接用保留声明、不得用
Google/作者名背书；Dart SDK 等组件另有各自许可证，真打包时
SBOM 逐项登记。本批只学设计未复制代码，未安装未运行未碰
真实账号/设备。贸易只是其中要干的活，不单列核心。

## 三堆

已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、
遥测默认关、localhost 绑定+审批保留、控制台形状锁定（桌面
三区+手机 Companion 独立同后端）、无主人登录墙、Tauri 能力
判定（100）/Electron 硬化判定（101）、Wails 102 活线不撞。

缺且值得学（已落地）：平台通道判定唯一权威
`desktop_value.judged_platform_channel/channel_may_call` +
构建模式判定 `judged_build_mode/build_may_ship`——学 Flutter
通道命名与构建纪律：通道必须反域名命名空间（前缀/名）且在
精确 allowlist 上，通配/空表/垃圾读 None 永不调用，未命名
空间与未注册各具名拒绝；热重载与断言只许 debug，debug
横幅永不进 release，混淆必须配 split-debug-info，构建特性
五旗必须显式写明（缺旗 refuse_unstated_build_features），
垃圾读 None 永不交付。

不学：整套 Dart/Flutter 当第二控制台权威（形状 Hughes 锁定，
桌面壳 Tauri/Electron/Wails 已三家判定，只许一家真接线，
再加 Flutter 是第四权威）、Material/Cupertino 整包照搬界面、
pub.dev 依赖不钉版直装、add-to-app 模块嵌入绕审批、
平台视图 hybrid composition 当默认。

登记触发：插件联邦背书判定（endorsed 实现才默认）、pubspec
依赖钉版/发布者验证判定、通道编解码类型界判定、图标
tree-shaking 与资源准入判定、签名分发判定——待真移动/
桌面壳选型接线（选定一家才接，余判定保留不双权威）。

## 嘲讽（60 法，每完成必带，含干活方式）

法2 人家一套代码六平台真跑、热重载秒改秒看，贾维斯判定
本批还账、真跨平台壳没选型没接主人日常，手机 Companion
还是单文件 HTML；法1 约 18 万星 BSD 装上就能出包，对 CI
红/真后端没接/Windows 没验/正式包没有/Release 为零老四条
全欠；法23 人家下载就跑贾维斯下载点空气；干活方式：审计
判定又添一块砖、88+ 份 journal 堆山真接线没通，桌面壳
判定攒了四家真壳一家没选，ci-watch 回报欠三天；法29
跨平台壳与订机票陪聊天贸易同级，哪件都没真接通。
自嘲清单：本批交的是判定不是壳，七帽戴了也别冒充交付。
承诺到期：真后端估计 12 月 31 日至 1 月 2 日挂墙不变。
盲抽自验：抽 battery 无命名空间通道当场
refuse_unnamespaced_channel，抽 release+hot_reload 当场
refuse_hot_reload_non_debug（守卫覆盖）。

未验：CI 终态、全量 conftest、真 Flutter/移动壳接线、
Windows 真机、对方运行时、Hughes 目检。
