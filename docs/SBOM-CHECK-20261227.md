# SBOM-CHECK 20261227

范围：供应链发布门残留面（`src/security/supply_chain20.py` sbom_check/audit_lockfile/parse_vuln_report + `scripts/generate_sbom.py` parse_requirements/sbom_components）；diagnostics 呈现面、sbom 生成器续行修复已判定面未重做，探针只临时目录先实证。

判定唯一权威 `src/common/sbom_value.py`。

真缺陷与修复：
1. 垃圾组件（字符串/数字/None）被跳过读 ok、空组件表 ok。现非 dict 组件计 missing、空表 unparseable。
2. 空许可证形状（`{"license":{}}`、`"false"`、空 expression）照过。现只认有界 id/name/expression。
3. 容器组件名 repr（含 secret）骑行 missing_license。现 exact 有界文本，垃圾读 unknown。
4. 哈希续行格式误报 missing_hash（pin 行尾 `\` + `--hash` 续行）。现续行合并判定，哈希须 sha256 形；容器/空锁文件假 ok 现 fail-closed，零 pin 不 ok。
5. 漏洞报告垃圾行跳过假 pass、裸串 packages/vulnerabilities 逐字拆。现 exact 形状，垃圾 unparseable fail。
6. findings 容器 id/package/fixed secret 骑行、容器 severity 读 unknown 照 pass。现 exact 有界文本，unknown 严重度 fail-closed。
7. generate_sbom：重复 pin 静默覆盖、空版本 IndexError 裸崩、SBOM 重复组件覆盖/垃圾组件崩。现中性 ValueError fail-closed。

验证：守卫先红 7 后绿 7；窄回归守卫+candidate20 两例+sbom_generation 四例 13 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真上游报告。
