# Home Assistant 审计（队列 125）— 2026-12-29

对象：home-assistant/core 约 9.3 万星（队列快照），智能家居/设备集成/本地自动化。
许可证：代码 Apache-2.0（官方 contributors 许可页与 core LICENSE.md 多源核实：
“Code is released under the Apache License 2.0”），可直接用保留声明；文档
CC BY-NC-SA 4.0 不拿，集成/品牌/云订阅各自条款另核。本批只学设计未复制
代码，未安装未运行未克隆未碰真实账号/设备。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、遥测默认关、
  localhost 绑定、主人房屋设备归主人指挥、事件传播 Space/环路判定。
- 缺且值得学（已落地）：本地优先 + 具名集成 + 触发/条件/动作自动化。
  落地 **家居自动化准入判定**
  `automation_value.judged_home_automation/home_automation_may_run`
  唯一权威（先查 automation/device 既有判定，无家居准入判定，不双写）：
  集成须在注册表、设备同 Space 且绑主人、本地控制优先（云端须主人批准）、
  危险动作（门锁/安防/加热/车库门）必过审批、触发防抖 0–3600 秒/
  每小时 ≤120 次有界、凭证不外发、远程暴露须主人批准、垃圾读 None 永不执行。
- 不学：整套 HA 当第二家居/控制台权威、云订阅默认面、社区集成不钉版直装、
  远程访问默认暴露、文档 CC BY-NC-SA 内容。
- 登记触发：集成钉版/校验和判定、设备状态新鲜度判定、自动化冲突判定、
  能源数据准入判定，待真家居接线。

## 验证
守卫先红 ImportError 后绿 5 passed；窄回归 home-assistant+easyocr+zulip
15 passed（`--noconftest` 标注，终态以 CI 为准）；ruff F,E9 净。
盲抽：alarm 无审批具名拒、边界值 run、通配集成读 None。
七帽自嘲：判定一块砖，真家居没接；承诺真后端估计 2026-12-31 至
2027-01-02 挂墙不变，本批不算还。
未验：CI 终态、全量 conftest、真家居/真设备接线、Windows 真机、
对方运行时、Hughes 目检。
