# 协议核查续批 c 登记（2026-12-28）

范围：协议残留影子/隐形/一致性形状；首批（ACP 帧/jcode
NDJSON 形状）、envelope-check（evil hooks/巨 int/-0.0/bidi
method）已判定面未重做，探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/protocol_value.py`，影子折叠委托
`principal_names.shadow_fold_text`、method/id 标签委托
`usage_value.usage_label_or_none`、保留行脱敏委托
`redaction.redact_text`，不另立副本。

真缺陷与修复：

1. **影子信封字段第二身份**：`ｍethod`/`ｉd`/`ｅｒror` 是未知
   字段与真字段并存（exact+shadow 双 method、result+影子
   error 并存照收，影子 id 使请求读成通知）。现保留字段按
   exact/影子拼写规范一身份，全角版本 `２.０` 读真值，
   exact+shadow 冲突拒绝；error 的 code/message 同式。
2. **method/id 垃圾照骑**：全角 method 第二拼写、西里尔同形、
   NBSP/空格填充、纯标点、内含空格 method 照收；bidi id、
   全角 id 第二身份、空 id、天文 int id 照收。现 method/id
   经标签权威规范一身份（café/`session/prompt`/中文保留），
   填充/同形/纯标点/含空格 method 与 bidi/空 id 拒绝，int id
   限 int64。
3. **error 形状无界**：天文 code、空白 message、5000 字
   message 照收。现 code 限 int32、message 非空且 ≤4000。
4. **嵌套影子重复键**：params `{"a":1,"ａ":2}` 双骑、bidi 键
   照进帧。现 `_clean` 全层拒绝影子重复键与隐形/bidi/
   非字符键，café/中文键保留。
5. **NDJSON evil 崩+无界+保留行骑行**：evil str 子类
   splitlines 钩子崩解析；事件/unparsed 计数无界（5000 行
   全保留）；保留行 bidi 与 secret 原文照进结果。现 exact
   类型才过、事件 ≤10000/unparsed ≤1000/扫描有界且截断诚实
   标记、保留行剥隐形控制符并经脱敏权威处理。

验证：守卫 `tests/test_protocol_check_c_20261228.py` 先红 5
后绿 5 passed；窄回归 protocol 三批+acp+jcode **73 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：全角信封字段/method/id 今后
规范为一身份，同形/填充/纯标点 method 拒绝，NDJSON 超限
截断标记。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 ACP 子进程/jcode 二进制。
