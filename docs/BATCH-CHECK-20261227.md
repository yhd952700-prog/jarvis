# BATCH-CHECK 20261227

批核查续批：双引擎 image_batch 适配层 envelope/build/unwrap/
client/sidecar/judge 残留面。batch-check 20261226（batch_result/
工具批量/任务批量/批量雇佣）、bulk、cache batch、chunk
batch.chunked、TS 判定核心未重做，探针先实证。

判定扩唯一权威 `src/common/batch_result.py`
（`judged_batch_space/method/params`、`batch_error_parts`，
委托 `failure_value` 不另立副本）：

1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍 `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃，真 typed 事实保活。
3. 非映射 response/error 崩 unwrap，容器 error name/message
   repr 回吐、拒绝 params secret 骑行。现中性判定，真 TS
   拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   零触达 sidecar，malformed fail-closed。

验证：守卫先红 6 后绿 6 passed；回归守卫+dual image_batch
12 passed、batch 20261226+batch_result 7 passed
（`--noconftest` 高载标注，终态以 CI 为准）；bulk 守卫
本机 venv 缺 `tenacity` 既有环境未验；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机。
