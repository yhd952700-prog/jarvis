# COOKIE-CHECK 2026-12-27

Cookie 残留面；设备 Cookie 解析（relay-check-b）、入站头解析
（header-sweep）已判定面未重做。判定唯一权威
`src/common/cookie_value.py`（`judged_storage_state`），浏览器
会话保存/载入消费；脱敏形态归 `src/common/redaction.py` 本体。
探针先实证。

## 真缺陷与修复
1. **会话假保存**：storage_state 的 cookies 为字符串时按字符数、
   origins 为字典时按键数报 saved；非 dict/int cookies 写完
   文件才崩（半成功留坏文件）。现保存前判定，垃圾拒绝且
   不写文件，计数只认判定后列表。
2. **载入不判形状**：只查顶层 dict，cookies 为 str/int、条目
   name 为容器（含 secret）直达 Playwright。现载入后同一判定，
   只认 Playwright 形状（字段有界真类型、expires 有限非 bool、
   sameSite 枚举、未知键丢弃），垃圾 fail-closed 拒绝载入。
3. **脱敏漏形态**：`Cookie a=..; b=..`（空格）、`cookies: ..`
   （复数）、`set_cookie=..; b=..`、`cookie=..; session=..`
   第二段凭据明文。现整行判定替换；`{"cookies": 3}` 计数
   JSON 不误吃（值须含 `=` 形状）。

## 验证
守卫 `tests/test_cookie_check_guards.py` 先红 14 后绿 17 passed；
回归 browser-check + redaction-check 13 passed / 1 红为既有
审批过期时序面（stash 对照同红，`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、真 Playwright 会话、Windows 真机。
