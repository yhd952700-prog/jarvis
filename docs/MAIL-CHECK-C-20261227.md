# MAIL-CHECK-C 20261227 — 邮件核查续批 c

范围：邮件规则处理/落盘/邮箱状态残留 + Gmail 发送应答/
规则应用残留。Brevo（mail-check-b）、Gmail 同步/策略 verdict/
拼写（email-check）、IMAP 企业邮箱（enterprise-check-b）、
附件（attachment-check-b）、收件箱/分诊已判定面未重做。
探针只临时目录先实证全中。判定扩唯一权威
`src/common/mail_value.py`（严格 JSON 委托 atomic_value）。

## 真缺陷与修复
1. **规则文件重复键翻开关**：`enabled:false` 后重复
   `enabled:true` 后者胜照开；无界整读、5000 条全量判定。
   现 1MiB 有界严格 JSON（重复键/NaN 整文件拒绝读无规则）、
   扫描封顶 1000；seen 去重文件同口径。
2. **落盘形状/错误回吐**：裸串 rules 逐字迭代崩面、重复 id/
   未知 action 错误原文回吐 id/action、子类 to_dict 钩子。
   现 exact list/EmailRule、判定字段重建落盘、错误中性。
3. **处理容器 repr 骑行**：容器 sender/subject `str()` 进
   计划标题/目标/步骤，容器 rule id 崩、容器 owner 照进
   计划、裸串 rules 崩、容器 plan_id 原样回。现 exact
   有界文本判定，容器不命中/读空，owner 垃圾零计划拒绝，
   plan_id 只认 exact id，非 dict 计划结果不崩。
4. **摘要/启用假值**：容器摘要崩面记 failed 但异常原文进
   日志、十万字摘要全量回、直构 `enabled="false"` 真值
   照命中。现 exact 文本封顶 10000、日志只记异常类型、
   enabled 只认真 True、匹配 haystack/条件 exact 有界。
5. **假接通**：`configured="false"` 真值读已接通、容器
   status 原样回。现只认真 True，status exact 有界或 None。
6. **Gmail 发送/应用**：发送成功但应答 JSON 垃圾崩且原文
   外抛、容器 id `str()` 回、子类 subject/body 钩子；
   apply_mail_rules evil dict 崩回吐、容器 id/name 进草稿、
   rules 无界。现应答垃圾诚实 sent+空 id、exact 字段、
   exact dict/rules 封顶 200、草稿字段判定。

## 验证
守卫 `tests/test_mail_check_c_20261227.py` 先红 6 后绿 6；
窄回归守卫+mail-check-b+email-check+rule-check+google-check
29 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 Gmail/真账号。
