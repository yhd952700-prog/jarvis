# SUPPORT-CHECK 20261227

范围：客服草稿残留面（support_draft）；ticket-check 工单
适配/存储、draft-check 文本、TS 判定核心未重做，探针先实证。
判定唯一权威 `src/common/support_value.py`，文本委托
`draft_value`、Space 委托 `failure_value`。

真缺陷与修复：
1. 容器 space `str()` repr（含 secret）骑行作 Space 身份。
   现只认有界单 token，垃圾中性拒绝零回吐。
2. 存量坏行（非映射行）崩 list/transition，额外键 secret
   骑行读面。现读面清洗已知字段、坏行跳过，写面只回写
   清洗行，存量坏行不删。
3. 容器 channel/customer/draft 直达注入发送器。现发送前
   清洗判定，垃圾行零触达 sender；非 callable sender
   中性拒绝，不假装已发。
4. 篡改 verdict indices/index/长度/tier/status 崩或误导
   写面。现全判定 fail-closed，真 TS 动作（send 等）保活。
5. 账本无界整读。现 16MiB 有界，超限停操作保原文件。
6. 非 callable model_draft 崩。现中性拒绝零落盘。

验证：守卫先红 3 后绿 4；回归 support+dual
support-draft/support-ticket+ticket+draft 20 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真渠道账号。
