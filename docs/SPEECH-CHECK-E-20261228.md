# SPEECH-CHECK-E 2026-12-28

语音合成残留核查续批 e。判定仍归唯一权威
`src/common/voice_shape_value.py`，身份委托 approval/path
权威，敏感键剥离委托 memory 权威，不另立副本。

## 真缺陷与修复
1. `GLOBAL`/`Global` 是第二花费/归属桶（全角 global 已归
   未绑，大小写拼写漏）：`gateway_space_or_none` casefold
   归未绑，台账 GLOBAL 行不再成桶；`global-team` 保留。
2. 命名空间/别名/路径身份照骑音色与引擎：
   `agent:alice`/`human/alice`/`CON`/`a/b`/`alice.`/
   `alice:ads` 照作 voice_name、SynthResult voice/engine、
   模型声音名、provider 值，保留占位 `null` 照骑后三者。
   新增 `_identity_label_or_empty` 同判拒绝；café/中文保留。
3. 状态分节敏感键照骑：`api_key`/`password`/`token` 在值
   非 secret 形时原样进 status（含嵌套/列表行）。现委托
   memory `_sensitive_key` 剥离。

## 验证
守卫 `tests/test_speech_check_e_20261228.py` 先红 5 后绿 5；
窄回归 speech a–d + voice guards + e 79 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：GLOBAL 归未绑，命名空间/别名音色引擎今后拒绝，
状态敏感键今后剥离。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真云端账号/引擎。
