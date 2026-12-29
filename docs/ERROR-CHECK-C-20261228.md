# ERROR-CHECK-C 2026-12-28

范围：错误残留新形状；error 首批（CodedError/safe_error_message/
账号 deny）、errorcode 首批/b、definition 首批/b/c 已判定面不重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/error_value.py`（message 委托 errorcode `error_text`、
extra 委托 report params、影子键委托 retention `shadow_word`，
不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
标注照骑 message、敏感/影子键照骑 extra、影子 detail 键第二身份、
evil dict/str 崩、垃圾前缀藏真键。

## 真缺陷与修复
1. **标注/空格 token/bidi 照骑 message**：`my pin is 1234`/
   `teacher account:alice`/`team nu11`/credit score/信用分750/
   magiclink 粘连/bank_account 数字/U+202E/U+200B 照进
   CodedError message 与 detail，errorcode 面早已兜底。现委托
   `error_text` 兜底；`token count 5`/`bank account explained`/
   `password manager notes`/中文散文保留。
2. **extra 敏感/影子键与标注值照骑**：bank_account/pin_code/
   magic_link/credit_score、嵌套 ssh_key、`4uthor` 旁 `author`、
   标注/空格 token 值照进 extra/detail。现委托 report params
   清洗丢弃、首拼写胜；author/token_count/hint 保留。裸
   `key`/`value` 为既有通用 details 字段名，值干净未脱敏才
   窄恢复，secret 形/标注值丢弃。
3. **影子 detail 键第二身份**：`【code】`/`Code`/`【message】`
   旁 exact 字段照骑 extra。现 shadow_word 同判丢弃。
4. **evil dict/str 崩错误路径**：evil dict get/items 抛 secret
   崩 judged_error_detail、evil str strip 崩 message。现 exact
   dict/str，垃圾读中性兜底。
5. **垃圾前缀藏真键**：16 条 None 垃圾吃光 extra 16 键预算，
   真 hint 被藏。现便宜垃圾不吃预算，真键照读、封顶不变。

## 验证
守卫 `tests/test_error_check_c_20261228.py` 先红 5 后绿 6；
窄回归 error 首批/c + errorcode 首批/b + definition-c +
error_types authority + error_codes comprehensive +
error_detail pilot 首轮 74 passed / 2 红（裸 key/value 配套
误伤，窄恢复后相关 23 passed）；`--noconftest` 高载标注，
终态以 CI 为准。ruff F,E9 净；premerge 脚本不在稀疏树未跑
如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：上述拼写今后兜底/丢弃，
散文与干净通用字段保留。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
