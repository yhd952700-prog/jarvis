# THREAT-CHECK-B 2026-12-27

范围：威胁残留面——ThreatDetector 扫描截断/evil 形状、delegation/effective_verdict/findings 判定、SecurityChain 注入检测器/引擎、EmergencyControl 篡改、threat_patterns scope 回吐/mask 形状。threat-check 首批、skills-guard-check、governance-check 已判定面未重做，探针只临时目录先实证全中。判定唯一权威 `src/common/threat_value.py`。

## 真缺陷与修复
1. **扫描截断 fail-open**：200k 良性前缀、10000 节点、1000 子项、深度 20、5000 键大 dict 后的 payload 全读 clean。现 `_extract_text` 返回 truncated，截断/超深/不可判定形状读 POLICY_BYPASS 高危 finding；子项 islice 有界不全量物化。
2. **evil 子类钩子崩/骑行**：evil dict items/get 崩且 secret 回吐、evil str strip 返回 secret 作 delegation target、evil flag、property severity 崩 findings 判定。现全 exact 类型、unbound dict.get、安全属性读，垃圾 fail-closed 零回吐。
3. **verdict 垃圾照信**：effective_verdict 生成器/无界 severities 照算。现只认 exact list/tuple ≤10000，垃圾 dangerous。
4. **假检测器放行**：注入 FakeDet 返回 [] 放行 payload，垃圾 findings 崩链，引擎异常 secret 回吐/崩。现只认 exact ThreatDetector、findings 逐行复判定、引擎异常/垃圾诚实 deny 零回吐。
5. **紧急开关篡改**：`_active="false"`/`1` 读未激活照运行。现只有 exact False 开关，篡改读激活；fn 不可调用读 blocked。
6. **scope 错误回吐**：容器 scope secret 进 ValueError。现中性文案；mask_negated_forget 只认 exact str。

## 验证
守卫先红 4 后绿 4 passed；窄回归守卫+threat 首批+governance+governance-check+skills-guard **34 passed**（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
