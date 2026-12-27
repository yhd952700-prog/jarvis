# ERROR-CHECK 2026-12-27

范围：错误残留面——CodedError 三件套/detail/http_exception/extra、
safe_error_message 入参、账号 deny/structured_error_body/
from_account_error。ErrorCodeRegistry（registry-check）、错误消息
模板（template-check）、technical_detail（show-check）已判定面未重做，
探针先实证。

真缺陷与修复（新唯一权威 `src/common/error_value.py`，status/code
委托 registry_value、extra 委托 log_value.judged_jsonable）：

1. CodedError 垃圾 status（串/bool/99999/容器）/code（容器/空/
   带空格/超长）/message（容器/空/换行/超长）原样照收，容器 repr
   （含 secret）进 detail/HTTP 体。现 fail-closed 读 500 /
   internal_error / 服务内部错误，合法三件套不变。
2. extra 容器/secret 键/NaN/超长串原样存、经 deny 进错误体。
   现只留有界 JSON 值，secret 键名丢弃。
3. 篡改属性 detail/http_exception 原样回吐/崩。现复判。
4. safe_error_message 非异常照 str() 透传（None 读 "None"）、
   str() 崩时原文异常（含 secret）外抛、超长原文建无界 classes
   列表、容器 code 直送判定核心。现全 fail-closed，超长只送
   201 长度事实给 TS 核心按 code 选兜底。
5. deny/structured_error_body 垃圾 status/code/message/extra
   原样进 HTTPException/错误体；from_account_error 篡改 extra
   非 dict 时 `**` 崩。现全判定。

验证：守卫先红 5 后绿 7 passed；回归 error-detail pilot +
coded-error 单一权威/http 翻译 6 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge-gate 见 journal。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
