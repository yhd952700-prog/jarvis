# 台账核查续 2026-12-26

范围：财务账本（ledger-check 已做）旁边的三本账——
记账本 `src/calendar_ledger/ledger.py`（Expense/LedgerStore）、
升级账本 `src/upgrade/ledger.py`、selfmod 提案账本
`src/selfmod/ledger.py`。任务账本/用量账本不在本批
（任务统一与用量面另有批次）。已查安全未重做：记账
账号子树过滤与网关写闸、备注界（note 核查）、发票判定
归 TS 核心、升级/selfmod 无 WAL 与跨进程口径。

## 核查结论（真缺陷，探针实证）

- 记账 `account_ids` 裸字符串逐字拆：`account_ids="alice"`
  列出并能删除账号 `"a"` 的账，alice 本人的账反而看不见
  （与 principal 核查同类，删除面跨账号）。
- `occurred_on` 传 datetime 整段落盘，之后 list/月汇总
  每次读都崩——一笔坏账毒化整本账；传字符串 AttributeError。
- 金额 bool 落成 1 分、float 落成 REAL、字符串崩比较、
  巨值崩 SQLite 绑定（网关金额无上限）；`add_from_invoice`
  用 int() 把 1.9 截成 1、True 截成 1。
- 商家 list 崩绑定、十万字商家全落盘、分类换行/空分类
  落盘、int account_id 落盘；期间 month=13 静默读空、
  float 崩 format、True 读成年 1。
- 存量坏行（垃圾日期/金额）让 list/get/汇总整面崩；
  blob 分类/商家原样读出。
- 升级账本：detail list 落盘读回 list（消费方都按 dict
  用）；int kind 被 TEXT 亲和 str() 化、list kind 崩绑定；
  reason 无界；limit 垃圾崩、巨值无界；get 传 list 崩；
  存量 detail `'123'` 读回 int。
- selfmod 账本：edits dict / base_hashes list /
  test_command 字符串落盘读回错形；update 的 list reason
  崩绑定、int status str() 化；事件 detail list 落盘；
  存量 `'123'` edits、`'[1]'` hashes、`'"rm"'` command、
  `'[2]'` summary 原样读出。

## 修复

判定扩入既有唯一权威 `src/common/ledger_value.py`
（不建第二份账本判定）：金额真整数分 (0, 10^15]、分类/
商家/来源/账号单行有界、OCR 多行有界、account_ids 裸
字符串是一个账号且坏容器 fail-closed 读空集、期间真
整数在界、kind/status 标签、版本/路径、reason 诊断文
截断明示不拒记、detail 必须是 dict。limit 复用既有
`limit_value.clamped_limit`（垃圾回默认、巨值钳 1000）。
写面形状垃圾一律 ValueError 拒写，不截断不 str() 化
（reason 诊断文除外，截断带标记，拒记失败记录更坏）。
读面存量坏行：记账身份/日期/金额坏行跳过不毒化整本、
文本字段清洗（分类坏读「其他」保金额进汇总）；升级/
selfmod 存量错形 JSON 清洗成消费方形状。

登记残留：存量坏记账行不回写清洗（跳过读面，删数据
待 Hughes 批）；存量 account_id 非字符串读空串（旧数据
归根口径）；任务账本/用量账本不在本批；记账无单笔
冲销面（既有设计，未动）。

## 验证

新测 `tests/test_ledger_check_b_20261226.py` 先红 12 后
绿 12；回归见 JOURNAL-ledger-check-b-20261226.md。
主机高载 --noconftest 轻测，终态以 CI 为准。

未验：CI 终态、常驻旧树未含修复、真模型。
