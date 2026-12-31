# Browser check 2026-12-26

范围：浏览器残留面（`src/ai/tools/browser_tools.py` 形状边界）。
browser-next（submit 审批绑定/一单一次）、small-pieces
（secret-hold/sensitive/evidence）、space-isolation、sweep2
（submit 形状门/click scheme/出口脱敏）、computer-check 的
browser backend 面已覆盖，不重做。探针先实证。

## 真缺陷与修复

新唯一形状权威 `src/common/browser_value.py`（身份委托
`session_value`、有界文本委托 `action_value`）：

1. **sensitive 分类垃圾**：meta 非 dict 原 AttributeError 崩，
   `type=["password"]` 读不敏感。现非 dict/字段容器
   fail-closed 偏敏感（kind=unknown），空 meta 口径不变。
2. **构造/句柄形状**：`headless="false"` 原读 headed，现非真
   bool 落 headless（更安全）；cdp/channel/executable/download/
   storage/profile 路径与 space/agent 身份垃圾拒绝，不静默丢
   CDP 改启动别的目标；`BotBrowserHandle` 容器 bot_id 原照建
   executor，现拒绝。空串可选字段仍读未配置。
3. **动作参数**：navigate url/wait_until、wait selector/text/
   state/timeout（str/NaN/inf/bool 原崩）、read selector 垃圾
   拒绝且错误不回吐原值（javascript: 链接含敏感值同口径）。
4. **编号**：bool 标签/元素编号原当 index 1 行动，wrapper
   index str/float 原崩比较。现真非负 int 才行动，-1/None
   仍是缺席，垃圾编号拒绝不行动；tabs action 容器不回吐。
5. **填值**：容器 value 原被扣为 list secret、填入后脱敏
   TypeError 崩。现 value/selector 形状先判定，垃圾不填不扣；
   合法敏感填入仍扣住回 `[redacted]`。
6. **dispatch 身份**：host 注入 space `0`/False 原静默丢 Space
   隔离，agent `123` 变会话 `"123"`。现只认真文本身份，
   垃圾拒绝且不建会话。
7. **审批形状**：approval_id 容器原崩，record status/operation
   容器 repr 进错误，consume 谓词带 repr def_id。现只认真
   文本，垃圾读未知/空，错误不回吐容器。
8. **脱敏出口**：dict 键/set/frozenset/bytes 里的 held secret
   原照出（evidence 流水键同病）。现递归全覆盖；非字符串
   永不扣为 secret。

配套：`tests/ai/test_browser_computer_backend.py` 假页面
evaluate 对字段元数据 JS 回 dict（真 Playwright 同形），
此前回 False 被旧分类读不敏感。

## 验证

守卫 `tests/test_browser_check_guards.py` 先红 8 后绿 8；
回归 sweep2/small-pieces/space-isolation/submit-binding/
computer-backend 见 journal（高载 `--noconftest` 如实标注，
终态以 CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）；截图视觉面
敏感值仍可见（固有）；页面脚本自身提交/域名子请求解析
残余同前登记。如实未验：CI 终态、全量 conftest、常驻旧树、
真浏览器 E2E/真账号（Hughes 安装后自己接通）。
