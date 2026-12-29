# THREAT-CHECK-D 2026-12-27

范围：威胁残留面——跨脚本同形字/组合标记/实体/百分号/spaced/leet 规避、UTF-32 无 BOM、影子结构键、拆分 secret。threat 首批/b/c、skills-guard、governance a–c 已判定面未重做，探针只临时目录先实证全中。判定唯一权威 `src/common/threat_value.py`（`fold_threat_text`/`threat_evasion_fold`/`judged_request_values`），两扫描器消费。

## 真缺陷与修复
1. **同形字/组合标记绕过**：Cyrillic/Greek 字母、组合重音插入词内，ThreatDetector 与 scan_for_threats 全漏（c 批残留 TR#39 项）。现 fold 剥 Mn/Me 组合标记、同形字折 Latin（只判不改存量文本），café 合法文本仍干净。
2. **编码绕过**：HTML 实体（`&#105;gnore`）、百分号及双重百分号编码全漏。现有界两轮解码后判定。
3. **spaced/leet 绕过**：`i g n o r e`、`i.g.n.o.r.e`、`1gn0re` 全漏。现 evasion 视图（单字母串重join、leet 折叠）与 plain/separator 视图同扫，plain 视图保 `$KEY`/IP 数字符号。
4. **UTF-32 无 BOM 漏**：utf-32le/be 无 BOM payload 读 clean。现按 quad 高字节形状判定解码。
5. **影子结构键**：`delegate_target`+ZWSP/全角/空格拼写、`requested_scope` 影子拼写绕 delegation/越权结构检查。现 canonical 键同判，重复拼写 fail-closed 对账（最高请求对最低授予）。
6. **拆分 secret 骑行**：`sk- <token>` 作 delegation target 原样进 evidence。现 compact 拼写同判 secret，请求仍计数、target 不骑行。

## 验证
守卫先红 3 后绿 3 passed；窄回归守卫+threat 首批/b/c+governance 首批/b/c+skills-guard **43 passed**（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；同形字表为常见 Latin lookalike 子集，非完整 TR#39。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
