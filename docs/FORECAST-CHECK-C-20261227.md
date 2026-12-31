# FORECAST-CHECK-C 20261227

范围：forecast 残留面——双引擎适配信封/结果/异常形状、secret 骑行、verdict 拟合一致性；首批适配/verdict、b 步数/样本/Result 直构、presentation a/b 已判定面未重做，探针只临时目录先实证全中。

真缺陷与修复（判定唯一权威 `src/common/forecast_value.py`）：
1. **evil 映射钩子造信封**：evil Mapping/dict `get()` 伪造 `ok=True`+secret result 照过 unwrap；evil outcome/request 同理，params secret 值照进 sidecar。现信封/结果/请求只认 exact dict 发射形状（`forecast_envelope_or_none`/`forecast_outcome_or_none`），钩子永不跑。
2. **secret 骑行**：secret 形 space 照进信封；良性键下 secret 形 params 值（嵌套）照进 IPC；error name/message/reason secret 原文照进拒绝异常。现 space/params/error 全经 redaction 权威判定，secret/bidi 拒绝或中性化。
3. **异常文本回吐**：transport 异常类名可为 secret 形照拼报错；sidecar 拒绝 message property 钩子/evil str/10 万字 secret 文本照映射回信封。现类名只认有界标识符、拒绝文本只读存储字段 exact str 有界（`forecast_exception_name`/`forecast_refusal_parts_or_none`），垃圾 fail-closed 中性。
4. **verdict 编造投影**：projected 与 avg/slope/basis 拟合线无关照收（999999 投影）、空 projected、confidence 非 TS 四位舍入、basis 超样本走上限、垃圾 expected_steps 被忽略。现 projected 须为拟合线钳零值（相对容差 1e-9）、projected 非空、confidence 四位舍入、basis 封顶 1,000,000、expected_steps 垃圾拒绝。负均值序列仍合法（TS 口径）。

验证见 journal。存量坏行不删；CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
