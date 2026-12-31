# EXCHANGE-CHECK 2026-12-27

换算残留 exact/secret/无界形状核查。exchange-sweep
（同币种 rate=1、rate 量级、max_age）与 money-check
（exact snapshot/money、secret source、rate 指数、verdict
对账）已判定面未重做。探针只临时目录先实证全中。

## 真缺陷与修复

1. **来源假冒**：bidi/换行/控制符/surrogate 来源与
   200 万空格填充来源照算 provenance。现唯一权威
   `src/common/exchange_value.py` 的 `fx_source_ok`：
   exact str、原始长度 ≤256 先判、拒 Cc/Cf/Cs/Zl/Zp
   与 secret 形（委托 `session_value`）。
2. **TS facts 无界/回吐**：10 万位 minor 直进 BigInt、
   巨空格填充 rate trim 后照过、巨/secret 币种原文
   回吐错误、非字符串 space claim 过 guard、巨
   envelope/method 回吐。现 str fact ≤256、minor ≤38
   （Python 1e36 上限）、rate 原始长度 ≤64 先判、币种
   非 ISO 形中性报错、space claim exact 文本须等
   envelope、envelope ≤128 单 token、method 中性报错。
   判定仍归 TS money-time 唯一权威。
3. **契约信封未判定**：unhashable method 崩、secret
   method/error/异常原文回吐、容器 space str() 进
   envelope、secret extra params 骑 IPC、非映射
   response/error/outcome 崩、evil dict get() 造
   ok/result。现 `judged_exchange_*` 唯一权威（委托
   `failure_value`）：method/space/params 判定、params
   只留已知 typed-fact 键且值 exact 有界非 secret、
   unwrap 存量字段读 + judged error parts、真 TS
   refusal 保持 typed、transport/sidecar 异常只报
   类型名、垃圾 envelope 零触 sidecar。

## 验证

守卫 `tests/test_exchange_check_20261227.py` 先红后绿；
sidecar `money-time-judgement.test.ts` 补残留用例。
窄回归与终态见 journal（`--noconftest` 高载标注，
终态以 CI 为准）。

## 残留/未验

存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真汇率账号/数据源
（实时汇率数据源仍须 Hughes 批准）。
