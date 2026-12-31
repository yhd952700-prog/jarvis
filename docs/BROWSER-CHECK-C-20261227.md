# Browser check c 2026-12-27

范围：浏览器残留面续批（bool verdict 回填/route+DNS fail-open/
storage tmp 链接与载入/strict count/exact 形状/redact 环深/
守卫挂载）。browser-check、browser-check-b、navigation-check
已判定面不重做。探针只临时目录先实证全中。

## 真缺陷与修复

判定扩唯一权威 `src/common/browser_value.py`
（submit/consume/href/count/absence/choice + exact 容器文本）：

1. **审批消费假值**：consume 返回 `"false"` 被 bool() 读已消费，
   一单可重放。现只认 exact True。
2. **提交判定假值**：click 时 evaluate 回 `[]`/`""`/0/None 读
   非提交照点提交控件（绕审批）；submit 时 `"false"` 读提交
   控件，批准单点了删除按钮。现只认 exact True/False，垃圾
   click 拒绝、submit 拒绝、find 跳过。
3. **href scheme 绕过**：`\x01javascript:`、`java\nscript:`
   浏览器剥控制符照执行，startswith 漏检照点。现压缩控制符
   后判定，垃圾 href fail-closed。
4. **route/DNS fail-open**：route 守卫异常 continue_ 放行内网，
   file:/javascript: 子请求放行；DNS 空/垃圾答案过 SSRF 门、
   浏览器自行解析。现异常/垃圾 scheme abort，DNS 空/垃圾拒绝。
5. **storage tmp 链接覆写**：可预测 `.tmp` 跟随预置符号链接
   覆写目标文件。现随机 O_EXCL tmp + replace；载入拒绝符号
   链接/非普通文件、有界读、重复键/NaN 严格解析。
6. **strict count 垃圾**：count=-1/True 过唯一门照行动，
   `"1"` 裸崩。现 exact 非负 int 判定。
7. **exact 形状**：evil str/dict/list 子类钩子崩判定且 secret
   外抛（url/label/title/elements/download/evidence/links/
   downloads/count/chosen）。现 exact 类型，钩子不跑；absence/
   choice 判定替 `in ("", None)` 的 evil __eq__。
8. **redact 环/深**：循环/3000 层结构 RecursionError 崩出口。
   现 exact 容器、深度/节点有界、环安全；held secret exact
   有界 128。
9. **守卫挂载失败照用**：page.route 挂不上仍接入页面（无
   SSRF 守卫）。现拒绝接入，弹窗关掉，启动诚实报错。
10. 注册表/汇总垃圾形状、会话上限 512、Bot evidence/downloads
    回专属线程、下载同名计数封顶、close_tab 异常中性。

配套：`tests/ai/test_browser_computer_backend.py` 假 locator
href JS 回空串（真 Playwright 同形），此前回 False。

验证：守卫先红 7 后绿 7；窄回归浏览器九套见 journal
（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮）；截图视觉面敏感值可见固有。如实未验：CI 终态、全量
conftest、常驻旧树、真浏览器 E2E/真账号、Windows 真机。
