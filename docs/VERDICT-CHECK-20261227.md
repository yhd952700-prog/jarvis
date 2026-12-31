# VERDICT-CHECK 2026-12-27

判定残留面：双引擎 verification verdict 适配层
（envelope/build/unwrap/client/sidecar）；TS 判定核心与
verification 适配层 result/criteria 处理未重做，探针先实证。

## 真缺陷与修复

判定唯一权威 `src/common/verdict_value.py`
（委托 `failure_value`，不另立副本）。

1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍 `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐。现中性判定，真 TS 拒绝仍 typed
   带 reason。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   零触达，malformed fail-closed。

## 验证

守卫 `tests/test_verdict_check_20261227.py` 先红 3 后绿
3 passed（`--noconftest` 高载标注，终态以 CI 为准）；
dual verdict 套件 3 红为稀疏树缺 `src.ai` 既有环境
（stash 对照同红）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机。

## 续批 b（影子/隐形/一致性）

探针只临时目录先实证。判定仍归唯一权威
`src/common/verdict_value.py`（委托 failure/audit/principal
影子判定，不另立副本）。

1. 全角 Space/method 是第二身份，同形/填充/非字符/纯标点/
   保留 Space 照骑。现全角规范一身份，上述拒绝；
   `global_legacy` 本桶保留，café Space 保留。
2. 分隔拆分 secret 照进 params（嵌套/list）与 error 文本，
   -0.0 照骑。现拆分 secret/隐形字符串丢弃、-0.0 归一。
3. 影子 ok/error/name/reason/message/outcome 藏真值，
   ok 旁 error 读成功，影子拼写 typed refusal 丢失。
   现影子字段读真值、冲突/ok+error 拒绝畸形。

验证：守卫 `tests/test_verdict_check_b_20261227.py` 先红 5
后绿 5 passed；窄回归 +aggregate-c 12 passed
（`--noconftest` 高载标注，终态 CI 为准）；ruff F,E9 净；
premerge 脚本不在树未跑如实；tests 零删除。
残留：存量坏行不回写不删。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar、Windows 真机。

## 续批 c（2026-12-28）

探针只临时目录先实证。判定仍归唯一权威
`src/common/verdict_value.py`，不另立副本。

1. evil method 容器/生成器钩子运行。现 exact
   list/tuple/set/frozenset 才过，钩子不跑。
2. 非 bool ok（1/"true"）照骑信封。现 ok 须 exact bool。
3. typed refusal bidi/隐形字符照骑。现拒绝（正常换行保留，
   café/★ 保留）。
4. 保留占位 Space（null/none/undefined/n/a，含全角/大小写）
   照骑。现拒绝；`global_legacy` 本桶、café Space 保留。

验证：守卫 `tests/test_verdict_check_c_20261228.py` 先红 4
后绿 4 passed；窄回归 verdict 三批+dual **15 passed**
（`--noconftest` 高载标注，终态 CI 为准）；ruff F,E9 净；
premerge 脚本不在树未跑如实；tests 零删除。
残留：存量坏行不回写不删。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar、Windows 真机。
