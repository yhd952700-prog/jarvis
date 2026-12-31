# Trivy 审计登记（队列 96，2026-12-29）

对象：aquasecurity/trivy，41,490 星（2026-12-29 公开页实测），97 releases。
许可证：Apache-2.0（仓库 LICENSE/NOTICE 在位，公开页核实），可直接用保留声明；
本批只学设计未复制代码，未安装未运行未碰真实账号/镜像。贸易只是其中要干的活，不单列核心。

## 三堆
- 已有更强：审批门/对外必问、Space 隔离、无默认模型、花费上限、遥测默认关、
  OSV 漏洞门判定（worst severity、unknown fail-closed）、SBOM/lockfile 判定、
  秘密脱敏边界、localhost 绑定。
- 缺且值得学（已落地）：Trivy 报告准入判定 `sbom_value.judged_trivy_report`
  唯一权威——此前漏洞门只认 OSV 形状，Trivy 跑完也进不了发布门。现：有界
  exact-type 行、重复 advisory+package 保留最重 severity、unknown 失败关闭、
  任一 secret 发现即 fail 且匹配文本绝不进判定输出、high/critical/unknown
  misconfiguration 即 fail、垃圾读 unparseable 永不 pass。
- 不学：整套 Go 扫描器当第二供应链权威、canary 构建进生产、漏洞库默认外联
  下载无钉版/无镜像、.trivyignore 无到期抑制、K8s operator 当核心。
- 登记触发：真 Trivy 二进制钉版+校验和接线、漏洞库离线镜像与新鲜度判定、
  抑制条目到期判定、SBOM 重扫判定、license 扫描准入，待正式包/CI 接线。

## 验证
守卫 tests/test_trivy_audit_guard.py 先红 ImportError 后绿 4 passed
（--noconftest 标注，终态以 CI 为准）；ruff F,E9 净。窄回归
test_dual_engine_pack_sbom 3 红为 sparse worktree 缺
scripts/generate_sbom.py，与本批无关，如实登记未冒充绿。
未验：CI 终态、全量 conftest、真 Trivy 运行、Windows 真机、Hughes 目检。
