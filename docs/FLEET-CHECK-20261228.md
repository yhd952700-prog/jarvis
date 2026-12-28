# FLEET-CHECK 2026-12-28

舰队残留新形状核查。kpi a/b/c（fleet bots 判定）、report a–i、
aggregate a–d 已判定面未重做。探针只临时目录先实证全中。
判定归唯一权威 `src/common/report_value.py`（舰队节行/计数/
时间戳），聚合判定仍归 TS 核心 `sidecar/src/fleet-status.ts`，
ops 舰队 fallback/state 判定仍归 `sidecar/src/ops-fleet.ts`。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **例程 id 恒空**：`_routines_section` 读 `id`，真存储写
   `routine_id`，每条例程 id 空、影子重复双计；容器/secret/
   影子文本与 inf/远期时间戳照骑。现委托 report 权威判定
   （routine_id/id 双身份不一致整行拒绝、影子去重、时间戳
   有限 [0,2100]、垃圾前缀有界扫描收集判定行至 cap、旗标
   只认 exact True——源存储已判定旗标，不再逐旗调 TS bool 核）。
2. **熔断节原样回吐**：secret hints/reason、巨/负计数、
   `"false"` 冷却照骑，一条垃圾行崩整节。现判定行（key 身份、
   计数封顶、冷却 exact True、hints 只认已知 bool 键、冷却
   秒有界、影子 key 去重、垃圾行跳过）。
3. **泵/队列/台账节原样回吐**：secret current-item/last-error/
   db_path、影子重复泵、字符串计数 int() 硬转进聚合参数；
   影子状态 `COMPLETED` beside 终态 `completed` 计 active，
   secret 状态与负计数照骑。现三节判定清洗（未知键丢弃、
   状态影子折叠一桶、计数判定、tasks 总数向上对账状态和、
   泵计数由判定行派生），聚合面再清洗一遍防原始生产者。
4. **篡改核心回包照骑**：负/巨/字符串 headline int() 硬转或
   崩，伪造节总数覆盖判定行。现 exact 形状+与送出
   行/计数一致性判定，不一致 fail-closed RuntimeError；
   节错误只报类型名不回吐异常文本（secret）；generated_at
   NaN/垃圾读真实时间。
5. **TS 聚合负/巨计数**：running_bots -3、active 1e15+7、
   重复 ledger 状态行双计、probation 三码碰撞一 Bot 三计。
   现计数 [0,1e12]、状态行唯一、active 总和封顶、三码须
   不同、行数有界。
6. **ops 舰队面**：大小写影子 Bot 双计、secret 名字/
   current-item、试用计数原样、篡改 verdict count 999 造
   舰队规模。现身份/名字判定去重（空 Bot 首行保留既有
   契约、重复空行去重）、泵判定键、试用计数判定、双回包
   形状/长度/count/代码范围一致性判定 fail-closed。

## 验证

守卫 `tests/test_fleet_check_20261228.py` 先红 7 后绿 7；
窄回归 fleet s3-4 + dual fleet/ops-fleet + kpi-c +
report-i + bool-c 27 passed / 1 红（ops 空 Bot 契约，
当轮修保留首行后 ops+守卫 11 passed）（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本
不在稀疏树未跑如实；tests 零删除。

## 残留/部署注意

存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：例程 id 今后读
routine_id、影子重复例程/熔断/泵只计一、字符串计数读 0、
旗标只认 exact True、台账 db_path 不再进舰队视图、核心
回包不一致整面 fail-closed。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
