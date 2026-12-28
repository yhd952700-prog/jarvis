# SCREEN-CHECK 20261227 画面生产面核查

范围：画面生产残留面——DesktopController 真机旗标/capture/
截图观察令牌/点击复核/预期元素复观察 + service screen_frame
错误与状态旗标；screen-privacy（首批）、SSE 消费面
（sse-check）、window/observation/desktop 已判定面未重做，
探针只临时目录先实证全中。判定唯一权威
`src/common/screen_value.py`，帧字节判定委托 sse 权威
`screenshot_bytes_or_none`（同一 16MiB 封顶），不另立副本。

## 真缺陷与修复
1. **假真机画面**：`is_real_backend="false"`/`1`/容器真值读
   真机，假帧可冒充真画面渲染；旗标属性抛异常裸崩。现只认
   字面 True，抛异常读非真机。
2. **capture 假成功**：list 数据转成 bytes、str/dict 裸崩、
   空/None 帧审计记 ok+verified、超限帧无界。现 exact 有界
   字节判定，垃圾读空字节 + 审计如实失败，调用方报不可用。
3. **空帧发点击令牌**：空/垃圾截图照发 verify-before-click
   观察令牌，str/None 裸崩。现垃圾帧 fail-verify 自暂停，
   不发令牌。
4. **evil-eq 令牌过点击复核**：epoch/sha256 的 `__eq__` 恒真
   对象冒充最新观察照点；原始 evil epoch 进审计参数崩掉
   审计条目、fail-closed 暂停没落地。现 exact 类型 epoch +
   64 位小写 hex sha256 常量时间比对，审计只记判定整数；
   复观察/点击后帧垃圾同判定 fail-verify 不点/暂停。
5. **预期元素假复核**：`supported="false"` 照复核、evil-eq
   身份值匹配任意元素、bounds int() 强转、元素裸串逐字拆。
   现 supported 只认字面 True，身份 exact 类型+值、bounds
   exact 整数、元素表 exact 有界 list/tuple、offscreen 只认
   字面 True。
6. **错误/状态回吐**：screen_frame 关闭错误原样回吐
   session_id；状态 paused/teach_hook_wired bool() 强转。
   现中性错误、旗标只认真 True。

## 验证
守卫 tests/test_screen_check_20261227.py 先红 6 后绿 6 passed；
窄回归守卫+sse+screen 首批+desktop_control+click_screen_verify
+backends_unify+clock-check-b **59 passed / 1 红**为
`--noconftest` 缺 AUDIT_DB_PATH 环境（设临时 AUDIT_DB_PATH
单跑该例绿，高载标注，终态以 CI 为准）；botconsole_h1 套因
稀疏树缺 ui2-workbench/index.html 收集失败（既有环境）；
ruff F,E9 净；premerge 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机真画面、真浏览器截图。
