# CI 红根 4：Dual-Engine skill-record 漂移（2026-12-29）

根因：不是去重/上限顺序漂移，是测试事实字段过期。skill-check-c
（bf5939b55）把事实键定版为 `code`/`target_code`，Python 期望模型
（src/common/skill_value.py `_record_list_expected`/
`_record_deps_expected`）与 TS 权威（skill-record-judgement.ts
listScan/dependencies/conflict）都读 `code`；唯独 TS 测试还发旧键
`token`/`target_token`，TS 读不到全落 -1，去重塌成 1 条：
capabilities 51 条期望 too_many 实得 ok keep[0]，dependencies
期望 keep 20 实得 1——与 CI Dual-Engine 两红逐字一致。

定版语义（Python 权威，双边本就一致）：先去重（首现保留）后判
上限——capabilities 去重后 >50 拒 too_many，dependencies 去重后
取前 20。修复只改测试事实键 token→code、target_token→target_code，
并加一条去重后恰 50 条放行的顺序证明（51 条含 1 重复→ok keep 50）。
生产代码零改动。

验证：node --test skill-record-judgement.test.ts 先红 2 后绿 6；
Python 窄回归 test_dual_engine_skill_record +
test_skill_check_c_20261227 --noconftest 8 passed（标注，终态以
CI 为准）。未验：CI 终态、全量 conftest、Windows 真机。
公开同步归 ci-watch 单例小批。
