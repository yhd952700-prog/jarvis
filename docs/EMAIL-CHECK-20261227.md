# EMAIL-CHECK 20261227 — 邮件残留面核查

范围：Gmail 收件箱同步记录/同步形状、成员邮箱策略 verdict
回填、邮箱拼写建议形状。Brevo（mail-check-b）、IMAP/Gmail
客户端（email-sweep2）、规则适配信封（rule-check）、策略
Space 形状（policy-e）已判定面未重做。探针只临时目录先
实证全中。判定扩唯一权威 `src/common/mail_value.py`。

## 真缺陷与修复
1. **Gmail 记录容器 secret 落库**：id/from/subject/snippet/
   date/space/owner 容器 `str()` repr（含 secret）进收件箱
   记录，十万字标题/摘要照存，换行 id 照收，垃圾日期原样
   回吐，evil 子类崩且 secret 外抛。现 exact 有界判定，
   垃圾字段读空、日期转不了读 None、垃圾归属戳整条拒绝
   （不丢戳读 global）。
2. **同步形状/错误回吐**：`max_results="false"` 原样传客户端，
   dict 应答逐键迭代，异常原文（含 secret）进 error。现
   exact int 钳 1–50 否则 10、只认 list/tuple、中性错误。
3. **策略 verdict 篡改照回**：`checked="false"`、bare-string
   域名表、容器 invalid/suggestion、额外 secret 键、伪造
   cap/valid/exceeds 全原样回调用方。现 exact 形状+事实
   对账，垃圾读诚实 unchecked（matches=None）。
4. **未检回显无界**：十万字域名原样回显、evil 邮箱钩子。
   现 exact 有界条目（单项 512、封顶 200），垃圾不回显。
5. **拼写建议形状**：容器 space repr 进 IPC、evil/超长
   邮箱照传、换行+十万字 suggestion 照回。现 exact 地址
   判定（超长读无建议）、Space 判定、suggestion 只认
   有界单行地址。

## 验证
守卫 `tests/test_email_check_20261227.py` 先红 5 后绿 5；
窄回归守卫+mail-check-b+f-true-ports 邮件例 33 passed、
rakazo-wire service 真 TS 5 passed（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 Gmail/真账号。
