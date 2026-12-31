# TWIN-CHECK-C 20261227 孪生核查续批

范围：孪生残留面——add 文本事实、kernel 工厂失败、网关契约
错误面、sidecar 异常提取、TS dispatch 原型方法；twin-check
20261226、twin-check-b、decision-check、scenario-check-b
已判定面未重做，探针只临时目录先实证全中。判定唯一权威
`src/common/scenario_value.py`（twin_text_fact），TS 核心仍是
条目判定权威。

真缺陷与修复：
1. **超长/垃圾文本误报空**：600 字、容器、surrogate 文本
   长度事实传 0，核心判 empty_text。现 exact 文本传真实清洗
   长度（扫描有界，超原始上限传上限+1），非文字传非空事实
   保同意→类别→文本门序，适配层如实拒形状。
2. **kernel 工厂失败原文回吐**：get_memory_kernel 异常
   （含 secret）直抛 list/summary/clear/delete/add。现中性
   DecisionTwinError。
3. **网关契约错误 500 + 写后假失败**：DecisionTwinContractError
   非 SidecarUnavailableError，全局处理漏掉，GET/POST/DELETE
   崩 500 回吐原文；写成功后 summary 契约失败同样直抛，
   客户端重试会重复记。现契约错误 503 中性文案，写后
   summary 失败回 summary=None 不报失败。
4. **sidecar 异常钩子/拒绝原文骑行**：evil message 属性
   钩子崩且回吐 secret，拒绝 message 无界原样进信封。现
   exact 文本前缀判定，reason 只认小写词形，message 固定
   中性文案不回吐。
5. **TS 原型方法崩**：method=constructor/toString/__proto__
   带 params 时 allowed 原型查找命中函数，keys.includes
   TypeError 崩而非 unknown_method 拒绝；未知方法名原文
   回吐。现 own-property 查找，拒绝文案不回显方法名。

验证：守卫先红 5 后绿 5；窄回归 twin 三批+decision+
dual decision-twin 23 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
