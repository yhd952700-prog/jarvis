# 浏览器（真浏览器自动化，能力阶段）

> 宪章决定 ④ 第二项。唯一真相源：代码在 `src/ai/tools/browser_tools.py`
> （驱动与五个工具函数）、`src/ai/tools/plugin_tools.py`（插件工具表与
> `build_plugin_tools`）、`src/gateway/chat_tool_settings.py`（分档表
> `CHAT_TOOL_GRADES`）、`src/workflow/store.py`（审批单存储）。
> 本文档只转述代码，不另造口径；冲突时以代码为准。

## 一句话

Playwright headless-shell 驱动藏在现有插件工具范式之后：只读浏览
（打开/读文/点链接/填表）无需审批直接跑；提交表单是对外动作，必须
工作流审批单已 approved 且未过期，工具内实查 store 才动手。

## 五个工具

| 工具 | 干什么 | 分档 | 审批 |
| --- | --- | --- | --- |
| `browser_navigate` | 打开一个 http/https 链接，返回标题与状态 | B，默认关 | 无 |
| `browser_read` | 读当前页正文与链接（可按 selector 只读一个元素） | B，默认关 | 无 |
| `browser_click` | 点一个元素（链接/按钮） | B，默认关 | 无 |
| `browser_fill` | 给输入框填值（只改会话内状态，不提交） | B，默认关 | 无 |
| `browser_submit` | 提交表单 | C，默认关，开关要正式确认 | **每次提交须审批单 approved** |

分档登记在 `CHAT_TOOL_GRADES`（`jarvis.browser.*`，五个全在）；工具
登记在 `PLUGIN_TOOL_CATALOG` 与 `build_plugin_tools()`；缺任一处，
能力审计会报 missing_grades / 工具集缺口。

## 链路

```
Bot 工具调用
  → ToolRegistry.execute（ACTIVE 状态 + 聊天开关 + 权限 fail-closed
    + schema 校验 + 超时 + 审计）
  → browser_navigate / browser_read / browser_click / browser_fill
      （只读浏览：直接跑）
  → browser_submit
      → verify_browser_approval(approval_id)
          → store.get_approval：查无此单 → approval_not_found
          → 状态不是 approved → approval_required
          → operation 不是 browser.submit（无关已批单借用）
            → approval_binding_mismatch
          → 已过期（expires_at < now）→ approval_expired；
            expires_at 畸形 → approval_check_failed
          → store 查找本身抛错 → approval_check_failed
          → 全部失败路径都拒绝、不动手（fail-closed）
      → 定位提交控件后、点击前原子消费审批单
        （consume_approval：approved → executed，一单一次；
        重放/并发第二单 → approval_already_executed 不点击；
        点击失败审批已消费，须重新申请）
      → 先验控件形状：给定 selector 指向非提交控件（删除/普通按钮）
        回 not_submit_control 拒绝且不消费审批单；无 selector 找页内
        第一个 form 关联的真提交控件
      → 消费成功才点提交控件
```

## 安全边界（硬写进代码，不是口头约定）

- 只接受 `http://` 与 `https://`，`ftp://` / `file://` /
  `javascript:` 等一律拒绝。
- `browser_click` 撞上提交控件（`input[type=submit|image]`、
  `button` 且 type 不是 `button`/`reset`）只回
  `approval_required`，绝不点下去；要提交必须走 `browser_submit`。
- `browser_fill` 只改会话内状态，不提交；填完不等于发出去。
- 一个会话 = 一个浏览器 + 一个页面（`BrowserSession`），懒启动；
  `headless=False` 在没有图形界面的机器上诚实报错，不静默降级。
- 读文上限 8,000 字符，链接上限 50 条（截断后如实说明）。

## 环境

- Playwright Python 包与浏览器二进制必须配对：包版本决定
  `~/.cache/ms-playwright/chromium_headless_shell-<revision>` 的
  revision（uv.lock 锁定 1.64.1 ↔ 1248；1.65.2 ↔ 1255）。只升包
  不补二进制、或二进制缓存被清，启动即诚实报
  `Executable doesn't exist`（不静默降级）；补齐跑
  `playwright install --only-shell chromium`。只有 headless shell
  时 headless 能跑，headed（有界面）要另装完整 chromium。
- 启动方式与 `scripts/smoke_release_ui.py` 一致：
  `sync_playwright()` + `p.chromium.launch()`（默认 headless）。

## 测试

`tests/test_browser_tools.py`（20 测）：本地 `http.server`
（ThreadingHTTPServer，127.0.0.1 随机端口）当测试页，不碰外网——
打开 → 读标题/正文/链接 → 点链接到第二页 → 点普通按钮改页内状态
→ 填表 → 提交三态（无批/假批/真批，服务端以收到 POST 为证）；
另有审批验证单元（stub store：空 id / 查无 / 待批 / 过期 / 已批绑定）、
`tests/test_browser_submit_approval_binding.py`（无关单借用拒绝、
一单一次重放拒绝、畸形过期 fail-closed）、
接线测试（插件工具表 + 分档表全覆盖）与注册表全路径测试
（注册 → 校验 → 批 → 激活 → 执行）。

跑法：`TMPDIR=/tmp <venv>/bin/python -m pytest tests/test_browser_tools.py -q`

## 局限（已知，不藏）

- 每个 `BrowserSession` 只有一个页面；多标签/多窗口以后再加。
- `browser_read` 读的是渲染后的 innerText，不是源码；需要源码
  或网络级抓包的场景不在本轮范围。
- 表单提交只认工作流 store 里的审批单；审批单本身的创建/批复
  走现有审批中心流程（`src/workflow/store.py`），本轮不新增入口。
- headless-shell 没有真实用户界面：依赖真实鼠标/键盘/图形
  验证码的页面跑不通，这是环境局限，不是工具缺陷。

## secret-hold / sensitive / evidence（2026-12-26，OpenMausBot 小件）

- sensitive 判定唯一权威 `classify_sensitive_field`：type=password、
  autocomplete 敏感值（current/new-password、one-time-code、cc-*）、
  name/id/label/placeholder 关键词（密码/验证码/卡号/密钥等）。
  元素快照带 `sensitive`/`sensitive_kind`，且快照文本不再带
  input/textarea 的 value（按钮类除外），密码值不进模型上下文。
- secret-hold：敏感字段填入值扣在会话进程内，`browser_fill`
  返回 `[redacted]` 永不回显（vault_ref 注入同样）；后续
  read/elements 里出现同一值一律脱敏。普通字段照常回显，
  但误填已扣住的 secret 也不回显。出口递归脱敏（sweep2）：
  URL/title/links/href/placeholder/downloads/tabs/state/evidence
  流水任一字段出现同一 secret 都不回模型上下文（GET 表单提交后
  URL 带值同口径）；快照内部 selector 保留原值供编号定位。
- `browser_click` 拒绝 `javascript:`/`data:`/`file:`/`vbscript:`
  链接（与 navigate 只认 http/https 同口径），脚本链接不能绕过
  提交审批直接执行页面脚本提交。
- evidence 证据包 `browser_evidence`（只读）：动作流水
  （navigate/click/fill/submit，环形最近 200 条）+ 下载 + 标签数；
  填入值永不入包，敏感填入只记类别与长度；提交未批的拒绝
  也入包（ok=false + status）。
- 负测 `tests/test_browser_small_pieces.py`（11 测，假 locator 注入）。
