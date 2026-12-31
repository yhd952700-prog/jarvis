# MODEL-CHECK-D 20261227

范围：model-discovery verdict 回填（plan/timeout/status/parse_shape/parse_items/event/failure）+ 双引擎信封（build/unwrap/numeric/transport）；model 首批/b/c、discovery 首批/b 已判定面未重做。探针只临时目录先实证全中。判定扩唯一权威 `src/common/model_value.py`，TS 核心仍是发现判定权威。

真缺陷与修复：
1. 篡改 plan 路径穿越 `/../../admin?x=1`、任意鉴权头名（含 CRLF 注入）带 Key 发出、`is_ollama="false"` 真值放行内网/回环、`anthropic_version/auth_bearer="false"` 照读、额外 secret 键骑行。现 exact 形状+provider/key/base staged 对账，垃圾 fail-closed 手填零请求。
2. timeout verdict 99999 照用。现只认 min(staged,20) 精确值。
3. status verdict 垃圾照信。现与 status 精确对账。
4. parse_shape 篡改 shape/raw_key、parse_items index=-1 回绕选错模型、strip_prefix="false" 真值截名。现 shape 与 staged 对账，kept/unique 下标严格递增界内、verdict 与 unique/shape 对账。
5. event/failure 容器 reason/detail_code 崩且骑行。现 exact 判定，垃圾读 core_unavailable 手填零回吐。
6. 信封：容器 space repr 成身份、secret params 进 IPC、未知 method 回吐、unwrap 容器 error/secret 原文回吐、decode_numeric 容器值崩/回吐、transport/sidecar 异常原文骑行、outcome 垃圾崩。现全判定，错误只留类型名/中性文案。

验证：守卫先红 4 后绿 5 passed；窄回归守卫+dual discovery+discovery guards+model a/b/c 48 passed（`--noconftest` 高载标注，稀疏树回归文件抽临时目录跑，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 provider 账号。
