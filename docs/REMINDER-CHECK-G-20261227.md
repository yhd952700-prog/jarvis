# REMINDER-CHECK-G 2026-12-27（续批 g）

范围：提醒残留影子/隐形/一致性形状；a gateway/store、b reminder-time、
c reminders-cli、d settings verdict/input、f exact/secret/无界已判定面
未重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/reminder_value.py`。

## 真缺陷与修复

1. **影子身份分裂**：NFD/NFC 与 NBSP/表意空格拼写的 id/Space/标题
   是两个身份。现 NFC+Zs 折叠规范形，Space 名单去重随之收敛；
   ZWNJ/ZWJ 合法人名与正文 emoji 变体选择符保留。
2. **非字符/无实质**：U+FDD0–FDEF、U+FFFE/FFFF、纯组合标记/纯 ZWJ
   照进 id/标题，补充变体选择符照进正文。现拒绝/读空。
3. **影子状态误读**：`active`+零宽/大写读 cancelled 停掉真提醒，
   `daily`+NBSP 读 once。现可识别影子拼写读真状态/重复/ack，
   垃圾仍读 cancelled/once/None。
4. **run_at 假形状**：裸日期、0001/9999 年、带时区原样照存
   （describe 按 naive UTC 读，偏移时刻错位）。现须带时间成分、
   年份 2000–2100、带时区折算 naive UTC 规范形；
   created/updated/last_fired 未来读空。
5. **last_error 拆分 secret**：空格/NBSP/补充变体选择符插入的
   secret 绕 exact 脱敏。现 compact 后同判，审计面读空。
6. **重复一致性**：weekly 无 weekday、daily 无时刻照呈现假重复；
   outcome 篡改同形照收，epoch 0/9999 照读。现 clean 读 once、
   outcome 整份 fail-closed，epoch 年份 2000–2100（b 批 fixture
   同步生产者真 epoch）。
7. **巨长标题误杀**（f 批回归）：原始长度拒收使 10 万字合法标题
   整份报错。现标题/正文有界头部截断（500/cap），身份仍拒收
   不截断；f 守卫断言同步截断口径。

## 验证

守卫 `tests/test_reminder_check_g_20261227.py` 先红 6 后绿 6 passed；
窄回归 reminder a/b/c/d/f/g **32 passed**（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除（两处 fixture 同步生产者形状/截断口径）。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真排程器触发、真账号。
