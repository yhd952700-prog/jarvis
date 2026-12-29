# agent-browser 审计登记（2026-12-29）

对象：vercel-labs/agent-browser，Rust CLI 浏览器自动化，约 5.7 万星（队列口径）。
许可证：根 LICENSE 原文核实 Apache-2.0，README 明示 Apache-2.0，可用代码保留署名；
本批只学设计、未复制代码，注释保留出处。只静态审计公开 README/许可证，未安装未运行，
未操作真实桌面/账号，临时克隆已清理。

它是什么：snapshot 把页面读成无障碍树文本，每元素一个 ref（@e1），代理按 ref 行动、
再读页核对；后台 daemon 持浏览器跨命令存活，每 session 独立 daemon+浏览器，
空闲一小时关浏览器存状态；CDP 接 Chrome for Testing，可选 Lightpanda/Obscura 引擎、
云浏览器、iOS Simulator；skills 随版本走（薄 stub 指向 CLI 内技能，防版本漂移）；
MCP stdio；auth vault、域名白名单、动作政策、内容边界。

## 三堆
- 已有更强：审批门/提交审批绑定、Space 隔离、SSRF/egress 与 CDP 绑定判定（Obscura 批）、
  浏览器形状唯一权威、隐私遮罩、无默认模型。
- 缺且值得学（已落地）：snapshot ref 过期判定——ref 描述快照时刻页面，导航/DOM 变化后
  过期须重拍；贾维斯此前无此判定权威。落地 browser_value.judged_snapshot_ref /
  snapshot_ref_may_act：exact @eN（N>=1、无前导零、有界）且代次与当前快照代次全等才许动，
  过期/垃圾一律拒绝。登记触发：点击目标隐藏/禁用/视口外/被遮挡时失败不报成功、
  daemon 空闲回收存状态、skills 版本匹配薄 stub、域名白名单与动作政策面。
- 不学：无审批直跑 shell 命令形态、云浏览器默认、eval 任意脚本面、auth vault 形态照搬。

## 逐点嘲讽还账
1. 人家 ref 过期自动作废，贾维斯拿旧元素编号乱点——已落地代次判定。
2. 人家点击被横幅挡住就报错，贾维斯可能报成功——登记触发，待真浏览器面。
3. 人家 skills 随 CLI 版本走，贾维斯技能与版本脱节——登记触发。
4. 人家三端原生二进制，贾维斯正式包没有、CI 红、真后端没接——仍欠，如实。

验证：守卫先红（ImportError）后绿 4；窄回归 browser guards a/b/c+本守卫
24 passed / 1 红（test_approval_shapes_no_repr_consume 基线红，Obscura 批同红）；
--noconftest 标注，终态以 CI 为准；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实。
未验：CI 终态、全量 conftest、真浏览器/Windows 真机、对方运行时、Hughes 目检。
