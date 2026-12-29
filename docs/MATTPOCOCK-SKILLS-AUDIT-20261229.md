# mattpocock/skills 审计（队列 134）2026-12-29

对象：mattpocock/skills 约 35.5 万星（队列快照），个人工程 SKILL.md 技能包，约 39 个技能（promoted 约 27，余 in-progress/misc），MIT（Copyright 2026 Matt Pocock，公开源多源核实，可直接用保留声明）。本批只学设计未复制技能文本，未安装未运行未克隆。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：技能目录中文优先、真跑验证、审批门、Space 隔离、花费上限、无默认模型。
- 缺且值得学（已落地）：外部技能包准入判定 `skill_value.judged_skill_pack_admission/skill_pack_may_install` 唯一权威——上游安装器默认浮动 main、整包安装；贾维斯更严：钉版（latest/main 拒）、一次一个技能（整包拒）、只许 promoted 桶（in-progress/misc/deprecated 拒）、无触发 description 拒、受限许可证拒、带脚本未审拒、主人未批准拒、垃圾读 None 永不安装。
- 不学：整包 39 个技能当第二技能目录权威、浮动版自动更新、in-progress 技能进生产、个人工作流原样当贾维斯流程。
- 登记触发：技能文本逐个真跑验证、description 触发对账、钉版升级 diff 审查，待真技能接线。

## 七帽自嘲/承诺/盲抽
判定一块砖不是技能库；付费客户不为判定掏钱，野狗看得出没装。承诺：真后端估计 2026-12-31 至 2027-01-02 挂墙不变，本批不算还。盲抽：整包 39、latest、in-progress、未审脚本均具名拒绝（守卫覆盖）。

## 验证
守卫先红 ImportError 后绿 5，窄回归本批+Zulip 10 passed（`--noconftest` 标注，终态以 CI 为准；skill_manifest 守卫 sparse 缺 src/gateway 收集失败，既有环境问题非本批），ruff F,E9 净。未验：LICENSE 原文逐字、CI 终态、全量 conftest、真技能接线、Windows 真机、对方运行时、Hughes 目检。
