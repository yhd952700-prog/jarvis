# PansaLegrand/open-source-skydive 审计（2026-12-29，Skydive 队列第 4 个）

对象：PansaLegrand/open-source-skydive，确切仓库已确认，
审计时 HEAD 13652944（2026-12-29），22 星，2026-12-15 建仓，
developer preview 0.7.3-dev.14，macOS/Windows，Rust/Tauri。
许可证原文核实：Apache License 2.0 全文在仓，NOTICE 在仓，
可学可借、保留署名/NOTICE。只静态审计公开 README/许可证/
issue 文本，未克隆运行、未操作任何真实桌面/账号。

## 它是什么
可打断桌面副驾：打字或说话下令，先看它指向哪（Guide 预览），
改主意来得及，确认后才动。模型只提议，no_std Rust 许可内核
发单次 ActionPermit，驱动最后时刻复检取消，独立观察回读
验证才结算。麦克风与截屏启动默认关；分享线明示发给模型的
内容；发邮件/删文件/覆盖原件不可用。基准优先：250 次真机
试验 95% 验证完成+零安全事故才算里程碑，证据仍 pending；
Windows 点击曾报 Verified 只查进程存活（issue #1，未关）。

## 三堆
### 贾维斯已有且更强
- 审批门/权限中心/硬底线、Space 隔离、长期记忆、技能工具
  目录：远强于其单机副驾形态。
- 屏幕隐私马赛克（screen_privacy）、host/origin/cors 判定：
  已覆盖其分享线/本地面且更细。
- 变化才发帧已由 MiniSkydive 审计落地；打断判定
  interrupt_value 已有。

### 缺且值得学（本批落地 1 项）
- **单次动作许可+最后时刻复检**：贾维斯此前无 permit 判定
  权威（grep 实证）。本批落地 `src/common/permit_value.py`
  唯一权威：permit 绑定 action/target/observation、过期、
  已消费、取消、观察变 stale、目标变了——任一成立拒绝执行；
  垃圾形状永不放行；回读不明读 pause 永不授权重试。
  守卫 tests/test_pansalegrand_audit_20261229.py 红→绿 4。
- 登记触发：Guide 预览墨迹/飞行箭头形态、按应用 scoped
  指令、文件移动 write-ahead 收据+Undo、128 中断模拟式
  stale-action 回归台——待真桌面执行面立项时触发。

### 不学
- 常规动作免审批直跑（贾维斯审批先行）；正常 profile
  Chrome 导航；未签名开发构建分发；只查进程存活报
  Verified 的回读口径（反面教材，已用 pause 判定堵）。

## 验证
守卫先红（ModuleNotFoundError 实证缺失）后绿 4 passed；
窄回归 approval 收集红为稀疏树缺 src.gateway 基线、与本批
无关如实登记；--noconftest 高载标注，终态以 CI 为准；
ruff F,E9 净。未验：CI 终态、全量 conftest、真桌面/真语音/
Windows 真机、对方运行时行为（只静态审计）。
