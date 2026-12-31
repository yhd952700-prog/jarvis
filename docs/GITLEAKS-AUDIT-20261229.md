# Gitleaks 审计（队列 97，2026-12-29）

对象：gitleaks/gitleaks，约 3.2 万星（队列快照），Go 密钥泄露扫描器。
许可证：MIT（GitHub 仓库页核实），可直接用保留声明；本批只学设计未复制代码，未安装未运行未克隆。README 明示 feature complete、后续仅安全补丁、重心转 Betterleaks——登记为维护风险，不当长期核心依赖。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：独立 leak_scan 规则表（与脱敏链路第二意见、占位符尾巴必命中）、不可扫描 fail-closed、审批门/对外必问、Space 隔离、密钥后端加密、遥测默认关。
- 缺且值得学（已落地）：基线指纹抑制判定 scan_value.judged_leak_suppression/leak_finding_may_suppress 唯一权威——已知命中只能凭精确指纹（commit:path:rule:line）在主人批准的基线里抑制；行内 gitleaks:allow 评论与通配路径/正则白名单永不单独抑制（谁都能加的注释不能 silencing 真秘密）；基线外新命中永远 report_new；通配/垃圾基线条目读 None 永不抑制。
- 不学：整套 Go 扫描器当第二扫描权威（leak_scan 已是唯一）、222 条规则整包搬运、行内 allow 默认面、feature-complete 项目当长期核心、报告里带明文 Secret 字段（贾维斯命中报告不含明文值）。
- 登记触发：熵阈值判定（规则 secretGroup+Shannon 熵）、复合规则判定（required 辅助规则同现才报）、解码/归档深度上限判定、SARIF 报告形状，待真扫描接线。

## 验证
守卫先红 ImportError 后绿 6 passed；窄回归 gitleaks+keycloak 11 passed（--noconftest 标注，终态以 CI 为准）；scan-check 20261226 一例因 sparse worktree 缺能力对照文件失败，与本批无关如实记。ruff F,E9 净。未验：CI 终态、全量 conftest、真 gitleaks 运行、Windows 真机、Hughes 目检。
