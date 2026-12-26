# 欢迎核查 2026-12-26

范围：欢迎面后端判定——对外草稿问候（greeting）、首次运行
向导（first-run wizard）模型配置与「已配模型」判定。工作台
欢迎三步 UI 已由修复批 A1 落地，本批不碰界面文件（界面单
一负责人）。

## 真缺陷与修复

新唯一权威 `src/common/welcome_value.py`：问候名判定
（首行首词、NFC、控制/格式字符拒绝、64/128 字界）、模型
启用严格判定（委托 bool_value）、向导输入有界单行与
http(s) 地址判定。

1. **问候名注入/崩溃**：草稿问候取
   `(contact.get("name") or "").split(" ")[0]`——存量非字符串
   名字崩草稿生成；名字带换行注入额外行进对外草稿
   （`Dear Alice\nBcc: ...`）；模板 `{name}` 带原始全名
   无界。现问候名与模板全名同走权威：坏名读空、诚实
   `Hello,`，不编造名字。
2. **「已配模型」误判**：向导 `_has_enabled_model` 读任意
   真值 `enabled`，存量 `enabled: "false"` 也算已配、跳过
   选模型，聊天仍不可用。现严格判定，非 dict 行不崩。
3. **向导模型输入无判定**：`configure_ollama` /
   `configure_openai_compatible` 的模型名、地址、API Key
   空白/垃圾/换行原样落盘。现走权威拒绝（ValueError，
   GUI 调用方已捕获并报失败），合法输入去空白后保存。

## 验证

新测 `tests/test_welcome_check_20261226.py` 先红（权威
缺失）后绿 5 passed；向导回归
`tests/test_first_run_wizard.py` 共 16 passed；外部请求
`tests/test_external_requests.py` 8 passed；flake8 改动
文件 rc0。全部 `--noconftest`（主机高载如实标注，终态
以 CI 为准）。证据 JOURNAL-welcome-check-20261226.md。

## 登记残留

- 向导建管理员账号面与「无账号无登录墙」定版的关系属
  产品/正式包口径，本批未动账号流程，只修判定面。
- 问候只认首词英文式称呼；中文全名问候口径未改。
- CI 终态、常驻旧树未含修复、Hughes 视觉验收未验。
