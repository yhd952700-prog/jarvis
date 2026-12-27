# LEAK-CHECK 2026-12-26 泄漏核查登记

判定扩入既有唯一权威 `src/common/redaction.py`（脱敏/自检/PII），
扫描闸规则补 `src/common/leak_scan.py` 两条；scan-check 已覆盖的
scan_value 形状/占位符夹带/剔除清单、threat/governance 不重做。
REDACTION_VERSION 7→8，升版触发旧日志按新规则重扫一轮。

## 真缺陷与修复（探针先实证）
1. **独立 Basic/Digest 凭据漏脱敏且扫描闸漏判**：无 Authorization 头的
   `Basic <base64>` 原样保留、scan_text 零命中；Digest 参数只吃第一个词，
   `response=` 哈希与 username 残留且两道自检均放行。现脱敏整段遮
   （Basic 令牌须像 base64，避免误伤 "Basic understanding"），
   leak_violations 与 leak_scan 同补 Basic/Digest 规则。
2. **私钥块截断/小写漏脱敏**：无 END 的截断 PEM、小写
   小写 PEM 头（begin/private-key，两端各五连字符）密钥体原样保留，自检小写漏判。
   现大小写不敏感、END 缺席吃到文末。
3. **形状崩/repr 骑行**：`leak_violations`/`pii_violations`/
   `contains_secret` 对 list/bytes/int 崩 TypeError；`redact_text`
   对 bytes/list str() 化成 repr。现文本形状统一判定（str/bytes/
   PathLike），脱敏读空、自检读「不可扫描」fail-closed。
4. **redact_secrets 嵌套与词表漏**：嵌套 dict/list 里的 api_key/
   password 原样、authorization/cookie/credential 字段不遮、良性键下
   字符串里引用的 sk- 秘密原样、`monkey` 因含 key 子串误遮、
   非 dict/非字符串键崩。现递归判定、词元级凭据字段判定、字符串值
   过 redact_text 后再截断、形状垃圾判定不崩。
5. **PII 间隔手机号与结构化漏**：`138 0013 8000`、
   `+86 138-0013-8000` 漏脱敏且自检漏判；`redact_pii_obj` 不遮
   api_key/password 字段、手机号作 dict 键原样、bytes/set 原样、
   循环结构 RecursionError。现间隔手机号同判，结构化脱敏补凭据
   字段/键脱敏/bytes/set/循环与深度上限。

## 验证
守卫 `tests/test_leak_check_20261226.py` 先红 5 后绿 5；回归见 journal。
`--noconftest` 主机高载如实标注，终态以 CI 为准。

## 残留
存量坏行不回写清洗（删数据待 Hughes 批）；无 END 私钥块吃到文末为
fail-closed 取舍；真机诊断包/Windows 未验。
