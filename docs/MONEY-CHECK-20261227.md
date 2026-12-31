# MONEY-CHECK 2026-12-27

金额残留 exact/secret/无界形状核查。money-sweep 首批
（NaN/Inf/负金额 fail-closed）已判定面未重做；探针只
临时目录先实证。判定仍归唯一权威 TS 核心
`money.amount` / `money.time`，Python 只 exact 探针 +
verdict 对账，无第二判定。

## 真缺陷与修复

1. **evil __float__ 造金额**：float/int/str 子类与鸭子
   对象经 `float(value)` 钩子把 1.0 造 999、垃圾造
   777/555/444。现只认 exact int/float/str/Decimal/
   Fraction，子类与鸭子读 invalid。
2. **字符串冒充/无界**：`1_000`、阿拉伯数字串照收，
   20 万位数字串整段 float 解析。现 exact 有界
   （64）ASCII 数值文本，数值串既有契约保留。
3. **verdict 篡改回填**：篡改 amount `nan`/`inf`/
   `-5`/`999`、evil dict `get()` 造 123 原样返回。
   现 exact dict/amount、与探针值相等（含 -0 符号）、
   方法符号对账，否则 None。
4. **Money evil minor**：int 子类 `__str__` 把
   minor=1 格式化为 USD 999.00；巨 minor 崩
   int->str；secret 币种进错误。现 exact int
   （|minor|<=10^36）、币种只认 `[A-Z]{3}` 事实、
   formatted 与 minor/币种对账，篡改 frozen 字段
   format 拒绝。
5. **时间/时区错误回吐**：20 万字 timestamp 原样
   进 ValueError，secret zone 回吐，evil str
   timestamp 照解析。现 exact 有界（64）文本，
   错误只回有界安全回声或中性 `<redacted>`；
   parse/zone verdict 与探针事实对账。
6. **换算 evil 形状**：evil dict snapshot、鸭子
   money 对象照换算，secret 来源算 provenance，
   Decimal `1e999999` 过 rate 探针。现 exact
   Money/dict/币种、来源 exact 有界非 secret、
   rate exact 类型且指数有界、convert verdict
   minor/币种/formatted 对账后才构造。

## 验证

守卫 `tests/test_money_check_20261227.py` 先红 5 后绿
5；窄回归见 journal（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9；tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真汇率账号。
