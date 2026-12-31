# GDPR-CHECK-D 2026-12-27

范围：GDPR 残留影子/隐形/一致性形状；gdpr 首批/b/c、privacy a–f、
compliance/consent 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/compliance_value.py`（身份委托
catalog `label_or_none`，secret 判定委托 redaction）。

## 真缺陷与修复

1. **影子身份分裂**：NFD/NFC 与 NBSP/多空格拼写的 user/controller/
   project 是两个身份，NFD 注册的数据 NFC 擦除擦不掉（个人数据
   残留）。现身份面（cap<=256）委托 catalog 标签权威规范化；
   存量影子行在 access/export/erase/register 全解析合并，空规范
   行不再遮住存量行；擦除 scope 规范化匹配全部影子类别。
2. **非字符/无实质**：U+FDD0–FDEF、U+FFFE/FFFF、CGJ、变体选择符、
   纯组合标记照进身份/正文。现身份面拒绝，正文拒绝非字符/CGJ/
   纯标记、emoji 变体选择符保留，ZWNJ 合法人名保留。
3. **空格拆分 secret**：`sk- <token>` 绕 exact 脱敏进正文与
   details。现相邻 token 拼回扫描同判；details 按既有契约剥离。
4. **垃圾 cap/default**：`cap="x"` 裸崩、天文 cap 扩宽、limit/count
   垃圾 default 原样回吐、store cap 负数崩。现 cap exact 有界
   判定拒绝，default 同钳制，扫描 cap 判定。
5. **影子风险词藏义务**：篡改行 `risk_level="HIGH"` 读非 pending，
   通知义务被藏；`assess_breach("High")` 被拒。现可识别影子拼写
   读真等级（risk/priority 同判），垃圾仍读 None/medium。
6. **未来同意/处理**：granted_at 未来 80000 秒照读 active（容差
   86400 与全仓 300 秒不一致）；未来 started_at 处理记录照进
   Article 30 active 报告。现容差 300 秒，未来 started 不 active
   （垃圾 started 既有呈现契约保留）。
7. **details 无界**：总字符无界（50×100k 照收）、1e308 float、
   非字符键照骑。现总字符封 1M、float 封 1e12、隐形键拒绝、
   -0.0 归一；text_dict 规范化重复键整份拒绝，str_list 影子
   去重，容器扫描 islice 有界不整表物化。

## 验证

守卫 `tests/test_gdpr_check_d_20261227.py` 先红 6 后绿 6；窄回归
gdpr a/b/c/d+compliance 三批+consent 三批 95 passed，catalog 六批
+task-c 32 passed，hipaa/iso/pci/soc/registry-i 52 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面清洗/合并解析不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）；空 scope 全删既有语义
保留，`scope=[""]` 不再扩宽全删。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
