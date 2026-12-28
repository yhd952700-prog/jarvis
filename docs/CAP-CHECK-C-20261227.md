# 封顶核查续批 c 2026-12-27

范围：封顶残留影子/隐形/一致性形状。cap-check 首批
（Key 存量坏行/坏 JSON/bool 上限/allowed 拆字/ops cap/
team 动态帽）、capacity-check 已判定面未重做。探针只
临时目录先实证全中。判定仍归唯一权威
`src/common/key_value.py`（身份委托 usage-label 权威、
影子折叠委托 principal、拆分 secret 委托 audit），
ops/team/limit 接线委托，不另立副本。

## 真缺陷与修复

- **影子 Key 绕过封顶/吊销**：全角/NBSP/多空格 config_id
  是第二身份，影子行已吊销/设上限，真实 id 读无行放行。
  现 config_id/allowed_models/provider 规范一身份
  （NFKC+Zs 折叠+空白收敛，café 保留），同形/填充/
  非字符/纯标点/分隔拆分 secret 拒绝；evaluate 的
  id/model 同规范。影子 status 读真状态，填充拼写拒绝。
- **reason 骑行**：secret/bidi 原因照进审计/状态面。
  现拒绝，普通中文原因保留。
- **ops 影子字段藏 cap**：全角 `spend_cap` 字段被当未知
  丢弃，读无上限且不标 invalid；evil float 子类钩子
  伪造存量 cap。现影子字段读真值、exact+影子冲突读
  present-but-invalid，`_stored_cap` 委托 cap 权威。
- **team 动态帽**：evil int 子类钩子、secret/容器 state
  字符串化进组队实况。现 `judged_dynamic_cap` exact int
  + 已知状态词表（影子拼写读真状态），坏输出 fail-closed
  cap=1。
- **limit 形状**：evil int 子类进 rate/header 判定、
  巨 int 使 header 判定 OverflowError 崩、5000 位 token
  字符串使 int() 崩。现 exact 类型、有界扫描、巨值读 0/
  None fail-closed。cap 的 -0.0 归一 0.0。

## 验证

守卫 `tests/test_cap_check_c_20261227.py` 先红后绿
8 passed；窄回归 key/limit 守卫 12 passed
（`--noconftest` 高载标注，终态以 CI 为准）；
cap 首批回归 sidecar 高载超时未完成，如实标注；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：全角
config_id/model/provider 今后规范化为一身份，保留/纯
标点/同形身份拒绝。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
