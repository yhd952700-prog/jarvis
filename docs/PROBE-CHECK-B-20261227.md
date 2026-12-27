# PROBE-CHECK-B 2026-12-27

范围：pid/dependency 探针 verdict 回填残留面；probe 首批信封面、dependency-check、desktop probe 形状已判定面未重做，探针只临时目录实证。判定扩唯一权威 `src/common/probe_value.py`（`pid_probe_verdict_or_none`/`dependency_probe_verdict_or_none`），TS 核不动。

真缺陷与修复：
1. 篡改 `dead` 对正 pid 读成已证明退出（临时文件成垃圾可删）、posix 探针 ok 事实假 dead、平台事实假 windows 分支。现只认 TS 核真发精确形状且与 staged facts 一致，垃圾中性 TypeError fail-closed。
2. 篡改 `missing`/`present` 伪造或掩盖缺核心依赖、非空 missing 假 `healthy`、阻断项假 `continue`/`no_block` 读不阻断就绪。现逐 phase 与事实对账。
3. 非映射 verdict 崩、容器 action/source repr（含 secret）回吐、额外 secret 键骑行。现 exact dict/键集判定，零回吐。

验证：守卫先红 2 后绿 4 passed；窄回归守卫+probe 首批+dual dependency/pid+dependency health/check 27 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
