# React Native 审计（队列 104，2026-12-29）

对象 facebook/react-native（现 react/react-native）约 12.7 万星
队列快照，MIT（多源核实，Copyright Meta Platforms 一系），可
直接用保留声明；商标名/logo 另受商标条款。本批只学设计未复制
代码，未安装未运行未克隆未碰真实账号/设备。103 Flutter 活线
未撞。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费
  上限、遥测默认关、控制台形状锁定、手机 Companion 同后端
  同数据、配对+加密才远程（companion 判定）、桌面壳三家判定
  （Tauri 能力/Electron 渲染+IPC/Wails 绑定）。
- 缺且值得学（已落地）：原生模块准入判定
  companion_value.judged_native_module_admission/
  native_module_may_load 唯一权威——学 RN 新架构 TurboModules
  懒加载 host object + Codegen 类型化 spec（签名不符=构建错）
  + 0.82 起旧桥不再出货。贾维斯更严：无类型 spec 具名拒、
  旧桥模块具名拒、急切加载拒、未声明权限拒、敏感效果必过
  审批、垃圾读 None 永不加载。
- 不学：整套 RN 当第二手机 UI 权威（Companion 形状锁定）、
  Expo/OTA 热更新绕正式包与审批、Hermes 当第二 JS 引擎权威、
  社区原生模块整包引入、旧桥兼容层长期双架构。
- 登记触发：OTA 更新包签名/回滚判定、原生组件 Fabric 式
  声明判定、权限运行时撤销判定、JS 引擎字节码准入判定，
  待真手机 Companion 接线。

## 验证
守卫先红 ImportError 后绿 4，窄回归 RN+Electron+Tauri
14 passed（--noconftest 标注，终态以 CI 为准），ruff F,E9 净。
未验：许可证仓库原文逐字（多源核实）、CI 终态、全量
conftest、真手机/真原生模块接线、Windows 真机、对方运行时、
Hughes 目检。

## 嘲讽（60 法，每完成必带，含干活方式）
法2 人家一套代码真跑 iOS/Android 十一年、真用户以亿计，
贾维斯手机 Companion 判定攒了、真机一天没跑；法1 约 12.7
万星 MIT 装上真发布，对 CI 红/真后端没接/Windows 没验/
正式包没有/Release 为零老四条全欠；干活方式：壳类审计
Tauri/Electron/Wails/Flutter/React Native 连审五家，判定
五块砖，桌面手机壳一家没选没接，判定堆山冒充进展；
法23 人家 npx 就起真应用，贾维斯下载点空气；法29 手机
应用与订机票陪聊天贸易同级，哪件都没真接通。
