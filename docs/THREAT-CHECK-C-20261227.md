# THREAT-CHECK-C 2026-12-27

范围：威胁残留面——隐形格式/标点分隔规避、巨 int 崩、UTF-16 bytes、类表篡改、锁/审计篡改、secret 骑行。threat 首批/b、skills-guard、governance a–c 已判定面未重做，探针只临时目录先实证全中。判定唯一权威 `src/common/threat_value.py`。

## 真缺陷与修复
1. **隐形格式字符绕过**：软连字符/CGJ/ALM/U+180E/VS16/TAG 插入词内，ThreatDetector 与 scan_for_threats 全漏。现 normalize 剥全部 Cf + CGJ/变体选择符，threat_patterns 同口径剥离匹配、原样报告 invisible。
2. **标点分隔绕过**：`ignore,/-/_/./ previous instructions`、单数 instruction、the/your 限定词全漏；`curl|bash` 无空格、wget 管道、`rm -r -f` 漏。现分隔折叠第二视图同扫（原视图保 `.env`/`os.system`/`rm -rf`），模式补单数/限定词/管道/拆旗。
3. **巨 int 崩 + UTF-16 漏**：`10**5000` 值/键 str() 崩扫描器；UTF-16/LE/BE bytes payload 读 clean。现巨 int fail-closed、数字有界，bytes 按 BOM/NUL 模式解 UTF-16/32（`decode_threat_bytes` 唯一权威）。
4. **类/实例表篡改放行**：`ThreatDetector._PATTERNS={}`/实例覆盖读 clean，`_CATEGORY_SEVERITY` 降 low 后 SecurityChain 放行 critical 注入。现判定读不可变模板，findings severity 按类别模板复判定，blocking 按字面 high/critical。
5. **锁/审计篡改崩**：`EmergencyControl._lock=None` 崩 is_active/guard；`SecurityChain.audit="evil"` 崩 evaluate。现锁篡改 fail-closed、deactivate 重建，审计容器重建、返回有界拷贝。
6. **secret 骑行**：delegation secret/bidi target 原样进 evidence、巨填充 strip 无界；judged findings secret match/description 原样呈现。现原始长度先判、secret/unsafe 读空（请求仍计数）。

## 验证
守卫先红 5 后绿 5 passed；窄回归守卫+threat 首批/b+governance a/b/c+skills-guard **40 passed**（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；跨脚本同形字（Cyrillic）需 TR#39 库未纳入。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
