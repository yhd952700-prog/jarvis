# SCENARIO-CHECK 20261227 场景核查续批

范围：双引擎场景残留面——scenario validation / scenario
defaults 两适配 envelope/build/unwrap/client/sidecar/judge +
调用方 verdict 回填（scenario_sim、judge_defaults）；scenario
20261226、twin-b、causal、simulation 已判定面未重做，探针只
临时目录先实证两适配全中。判定扩唯一权威
`src/common/scenario_value.py`，信封委托 `failure_value`
不另立副本，TS 核心不动。

## 真缺陷与修复

1. 容器 space repr（含 secret）进 IPC 信封、十万字 space
   照收。现有界单 token，垃圾读 `global_legacy`，垃圾
   build Space 拒绝。
2. unhashable method 崩、未知 method 回吐、裸串 params
   崩、secret params 骑行。现全判定 fail-closed，secret
   键丢弃，evil dict 子类钩子不跑。
3. 非映射 response 崩 unwrap、容器 error repr 回吐、
   refusal secret params 骑行。现中性判定，真 TS 拒绝仍
   typed 带 reason，params 清洗。
4. transport/sidecar 异常原文回吐、垃圾信封触达 sidecar、
   非映射 outcome 崩。现只留类型名，垃圾零触达 sidecar，
   malformed fail-closed。
5. **validation verdict 回填未判定**：篡改 `outcome="ok"`
   照跑已被 steps 拒绝的推演，`step=-1`/bool/字符串回绕
   或崩。现只认 TS 核真发形状且与 step 事实一致（ok 须
   全步 ok，invalid 须首个非 ok 步的 code/field）。
6. **defaults verdict 回填未判定**：非映射崩、容器/未知
   error 回吐 secret、basis `"false"` 假依据、容器
   defaults/note/计数骑行或崩、假计数。现只认 TS 核真发
   形状且与聚合事实一致（basis 真 bool 且与事实一致、
   terminal/sample/daily_days 对账、defaults 数值文本或
   None、note 精确、唯一 error 形状 OverflowError）；
   聚合事实形状（计数/daily/events/float fact）IPC 前判定，
   容器/bool fact 中性拒绝。

## 验证

守卫先红 6 后绿 6；窄回归守卫+scenario 20261226+twin
18 passed（`--noconftest` 高载标注，终态以 CI 为准）；
真 TS 核心直验合法推演/拒绝/默认值/空账本均通。ruff
F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest
（本轮 conftest 回归 OOM 被杀，如实标注）、常驻旧树、
Windows 真机、真账号。
