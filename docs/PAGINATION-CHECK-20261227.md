# Pagination check 2026-12-27

范围：分页残留面——外部适配器分页参数与页信封
（GitHub/GitLab per_page+page、Figma page_size+cursor、
Stripe limit+cursor+kwargs+has_more/url/data）。
page-check 分页双引擎契约适配、TS 判定核心、CRM/Notion/
WordPress 已判定面未重做。探针先实证。

## 真缺陷与修复

判定扩唯一权威 `src/common/page_value.py`
（per_page_or_raise/page_number_or_raise/
page_cursor_or_raise/page_envelope/stripe_page_params）：

1. GitHub 9 处、GitLab 10 处 per_page/page 原样进请求：
   10^9/0/-1/字符串/bool/容器 secret/float 全照收。
   现真 int 判定 per_page 1..100、page 1..1000000，
   垃圾中性 ValueError 零回吐、零触达 API。
2. Figma page_size/cursor 原样：容器 secret、10^9、
   十万字 cursor 照收。现 page_size 1..1000、
   cursor 有界干净文本判定。
3. Stripe 七个 list 方法 limit 原样、starting_after/
   ending_before 原样、kwargs 可覆盖 limit 并塞未知参数。
   现 limit 1..100、cursor 有界判定，kwargs 只许
   starting_after/ending_before 且不许覆盖。
4. Stripe 页信封原样回吐：has_more="false"/1 读真假下一页、
   url 容器 secret 骑行、data 为 dict 时逐键造假行。
   现 page_envelope 判定：坏行跳过、has_more 只认真 True、
   url 只认有界干净文本、非 dict 结果读空页不崩。

验证：守卫先红 6 后绿 6 passed；四适配器全部 list 方法
默认参数冒烟正常（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
如实未验：CI 终态、全量 conftest、常驻旧树、
真 GitHub/GitLab/Figma/Stripe 账号、Windows 真机。
