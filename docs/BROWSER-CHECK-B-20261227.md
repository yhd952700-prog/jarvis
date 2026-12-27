# Browser check b 2026-12-27

范围：浏览器残留面续批（页面形状出口/下载记录/storage_state/
汇总/句柄/快照）。首批 browser-check、browser-next、small-pieces、
space-isolation、sweep2、computer-check browser 面不重做。探针先实证。

## 真缺陷与修复

判定扩唯一权威 `src/common/browser_value.py`：

1. **页面形状骑行出口**：page.url/title 容器（含 secret）原样进
   state/tabs/navigate/read/click/fill/select/submit，response.status
   容器照收。现 url/title 有界判定、status 只认真 HTTP 状态码，
   垃圾读空/None。
2. **read/elements 垃圾崩**：正文非文本、links/elements 非列表原
   AttributeError 裸崩，容器字段骑行。现 judged_links/
   judged_elements 判定，畸形 BrowserError 中性报错，字段有界。
3. **下载记录**：download.url 容器 repr、failure 原文无界（含
   secret）进 downloads/evidence。现 url 判定、failure 有界首行
   并脱敏、保存失败只留异常类型名；篡改 _downloads/_evidence
   字符串原逐字拆，现 judged 读空。
4. **storage_state 假计数**：cookies="abc" 读 3 个、origins dict
   读 1 个照样落盘；state 非 dict 裸崩；载入文件无界读。现形状
   判定不合格拒绝保存/载入（形状判定归 cookie-check 的
   cookie_value 唯一权威，本批只加文件 16MiB 上限）。
5. **工厂/汇总/句柄**：page_factory 回 None/字符串/数字原假
   started；summary 篡改句柄崩整表、started="false" 计已启动；
   _run _closed="false" 误报已关闭、timeout/fn 垃圾、异常原文
   回吐。现 page_like 判定、汇总只认真 True 与真列表计数、
   closed_flag+timeout/callable 判定、异常只留类型名。
6. **截图/快照/提交计数**：screenshot 回 list-of-ints 原 bytes()
   冒充 PNG；快照 elements 字符串/容器 selector 裸崩或触达页面；
   _find_submit count 字符串崩。现 PNG 魔数+字节+上限判定，
   快照 judged_elements 判定后才定位，count 只认真 int。
7. **异常回吐**：启动/导航/截图/审批查库/工具包装原回吐异常原文
   （可含带凭据链接）。现只留类型名，BrowserError 人话保留。

验证：守卫先红 6 后绿 6；回归首批+sweep2+small-pieces+
space-isolation+submit-binding+browser-tools+computer-backend
66 passed（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；
截图视觉面敏感值可见固有。如实未验：CI 终态、全量 conftest、
常驻旧树、真浏览器 E2E/真账号、Windows 真机。
