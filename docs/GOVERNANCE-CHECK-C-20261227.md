# GOVERNANCE-CHECK-C 2026-12-27 治理核查续批

范围：治理残留 exact/secret/无界与一致性形状——身份键/理由
secret 形、围栏与指令分类拼写变体、凭据形状第二判定、存量
状态一致性、垃圾执行身份、安全链裁定形状。
governance-check 20261226、governance-check-b、threat-check-b、
owner-check-b 已判定面未重做，探针只临时目录先实证全中。
判定扩唯一权威 `src/common/governance_value.py`（secret 形
委托 `session_value.secret_shaped_text`，分类归一化委托
`threat_value.normalize_threat_blob`，凭据兜底委托
`redaction` 权威）。

## 真缺陷与修复
1. **secret/零宽身份与理由骑行**：secret 形 bot/tool/item/op
   键与 pause/estop reason、actor 原样进 claim/状态/审计；
   零宽键造同名异字身份。现 `gov_key_or_empty` 拒 secret 形
   与 Cc/Cf/Cs/Zl/Zp、原始长度先判；新 `gov_actor_or_empty`
   治理面 reason/actor 同判（安全动作本身不因理由垃圾失败）。
   巨 int 时间戳此前 `float()` 崩 OverflowError，现先钳后转。
2. **围栏拼写变体伪造**：换行/零宽/半角括号/缺闭括号的
   【外部资料结束】变体落围栏外。现格式字符剥离后全拼写
   中和。指令分类全角/零宽/中文空格规避（ignore+零宽+
   previous、ｉｇｎｏｒｅ、忽 略 之 前）此前读干净，现归一化
   匹配；超扫描窗尾部标 scan_truncated 不读干净。
3. **凭据第二判定漂移**：本地 pattern 漏 xoxb/AIza/JWT/
   URL 口令/Basic/PGP/ENCRYPTED 私钥/ASIA/glpat/npm 等。
   现补形状 + `redaction.contains_secret/redact_text` 兜底，
   未列名 secret 形不读干净。prompt parts 总字符封顶
   200000，单 part 无界不再整段进清洗/组装。
4. **存量状态不一致**：estop active+stop_state=running 照
   呈现、规范化重复键（" alice "/"alice"）后者覆盖白名单
   扩权/claim 换主、巨 version、未来 triggered/stopped/at
   时间戳、未暂停的 stale pause_reason 全骑行。现 active
   永不读 running、重复规范键首行胜、version 有界、未来
   时间戳读 None、理由/触发字段只随在位状态呈现、pending
   op 去重。
5. **垃圾身份绕 per-bot 暂停**：`check_execution(bot_key=
   ["alice"])` 读 allowed。现身份在场但不可判定 fail-closed
   invalid_identity，缺席身份保基线。evil-eq scope 隐藏
   无效 tier 同修（exact present 判定）。
6. **安全链形状**：dict 子类请求读空干净绕检测、内核
   decision 额外 secret 键骑行返回、attributes 容器/secret
   值进内核、finding detail/evidence 无界 secret 骑行、
   实例属性 scan 覆盖真检测器。现子类请求阻断、decision
   只回判定、attributes 只认判定标量、finding 文本有界
   非 secret、检测器 unbound 调用。

## 验证
守卫 `tests/test_governance_check_c_20261227.py` 先红 5 后绿
5 passed；窄回归守卫+governance-check/b+governance+
governance-control s3-4+estop-check **57 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号/真 sidecar。
