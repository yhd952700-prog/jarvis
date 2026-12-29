# gstack 审计登记（2026-12-29）

对象 garrytan/gstack，约 14.4 万星（2026-12 中旬快照），HEAD 9bceba9f。
LICENSE 原文核实 MIT，Copyright (c) 2026 Garry Tan，可直接用保留声明；
本批只学设计未复制代码。只静态审计公开资料，克隆触发执行风险检查后
只纯文本查看、未运行其内容、未安装、未操作真实桌面/账号，临时克隆清理。

它是什么：编码代理技能包——/office-hours 质疑想法写设计稿、/review 读 diff
抓生产 bug、/qa 真浏览器复现修复加回归、/gstack-ship 跑检查开带证据的 PR；
/careful 破坏性命令守卫（hook 逐命令检查，HIGH 层直接拒绝不问）；
公开实测删输掉的技能（/investigate、/cso 已删）。

三堆：
- 已有更强：审批门/硬底线（它 headless 时 ask 变 warning、只有 block 停；
  贾维斯审批常开）、Space 隔离、命令 danger/sensitive 判定、派单 claim、
  记忆溯源、无默认模型。它的守卫可一键关（destructive_guard off），贾维斯不学。
- 缺且值得学（已落地）：HIGH 硬拒层——递归删根/家/系统/凭证目录、强推
  main/master、dd/mkfs 抹盘此前贾维斯只问不拒。落地
  src/common/command_value.hard_deny_name 唯一权威：上述三类直接拒绝；
  scratch/项目删除不硬拒，--force-with-lease 永不 HIGH，垃圾读 None。
- 不学：守卫可关、headless ask 降 warning、技能整包照搬、默认绑一家编码代理、
  项目正则规则文件照搬（只加规则的设计登记触发）。

登记触发：证据 PR（检查记录随交付）、删输掉技能的公开实测门、review 面板
多模型复核、SQL 删除先数行再问、项目级只加不减的守卫规则。

逐点嘲讽还账：人家 HIGH 层拒绝不问、贾维斯删根目录还先问一句——本批已还；
人家 PR 带证据、贾维斯交付证据散在 journal——登记未还；人家删输掉的技能、
贾维斯 602 技能逐个实测没跑完——欠着；14 万星真能装、贾维斯 CI 红/真后端
没接/Windows 没验/正式包没有——全欠，黑粉顶死盯着。

验证：守卫 tests/test_gstack_audit_20261229.py 先红 ImportError 后绿 4；
窄回归 command/danger 收集红为稀疏树缺 src.ai 基线（--noconftest 标注，
终态以 CI 为准）；ruff F,E9 净。
未验：CI 终态、全量 conftest、Windows 真机、对方运行时、Hughes 目检。
