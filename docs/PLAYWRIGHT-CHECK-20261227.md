# Playwright check 2026-12-27

范围：浏览器残留面（六页面检查密码面、桌面 backend 构造/
会话形状、工具 dispatch 会话、下载落盘链接、错误回吐与
原始异常、页面事件接线）。browser-check/b/c、navigation-check
已判定面不重做。探针只临时目录先实证全中。

## 真缺陷与修复

判定扩唯一权威 `src/common/browser_value.py`
（session_like/pages_base/pages_password_env，loopback 委托
`common.loopback` 不另立副本）：

1. **六页面检查密码外泄**：`--base` 任意地址、`--password-env`
   任意环境变量名，冒烟密码（或任意环境 secret）被填进任意
   页面。现 base 只认回环 http/https 无凭据，密码只认专用
   `JARVIS_PAGES_PASSWORD`，principal 有界判定；count 判定
   （`"false"` 照点崩 traceback），全部 Playwright 操作中性
   收口回 1/2，不回吐原文。
2. **backend 静默丢目标**：容器 cdp/executable、非 callable
   page_factory 被静默丢弃，改启动别的浏览器（或真浏览器
   代替注入假页面）。现垃圾拒绝；垃圾 session 构造拒绝，
   不再 close/navigate 原始崩。type_text 敏感字段脱敏回读
   是成功形状，此前误报 mismatch 假失败；state url/title/
   text 判定，evil 子类不骑行，session.state 异常如实空。
3. **dispatch 垃圾 session 落默认会话**：非 BrowserSession
   对象静默走默认会话，Space 隔离被丢。现只有 None 走
   默认/隔离，垃圾拒绝；默认会话被篡改形状拒绝；Bot
   handle state 走判定 started，不原始崩。
4. **下载悬空链接覆写**：`exists()` 对悬空符号链接为假，
   save_as 跟随链接写到下载目录外。现 O_EXCL 先占名，
   同名自动编号，save_as 失败删占位不留假文件。
5. **错误回吐/原始异常**：wait text、select value、strict
   selector、DNS host 原样进错误；locator wait/click/fill、
   read inner_text/evaluate、elements evaluate 原始异常
   崩出口（fill 异常可带填入值）。现全中性 BrowserError
   只留类型名，selector/text/value/host 不回吐。
6. **事件接线失败照用**：page.on 失败仍接入页面，弹窗
   页面不在 SSRF 路由守卫内。现接线失败拒绝接入并移出
   标签表。配套桌面 backend 假页面补 on 事件面。

验证：守卫先红 8 后绿 8；窄回归见 journal
（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮）；截图视觉面敏感值可见固有。如实未验：CI 终态、全量
conftest、常驻旧树、真浏览器 E2E/真账号、Windows 真机。
