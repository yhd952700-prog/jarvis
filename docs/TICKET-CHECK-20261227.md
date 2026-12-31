# TICKET-CHECK 20261227

范围：双引擎 support-ticket 适配层（envelope/build/unwrap/
client/sidecar）+ 工单存储残留面；confirm-check 票据过期、
zendesk/hubspot 适配器、TS 判定核心未重做，探针先实证。
判定唯一权威 `src/common/ticket_value.py`，委托
`failure_value` 不另立副本。

真缺陷与修复：
1. 容器 space repr（含 secret）进 IPC 信封、十万字 space
   照收。现只认有界单 token，垃圾信封读 `global_legacy`，
   垃圾 build Space 仍 `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message
   repr 回吐。现中性判定，真 TS 拒绝仍 typed 带 reason。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   零触达 sidecar，malformed fail-closed。
5. 存储面容器 subject/body/category str() repr 落盘、
   容器/十万字 reporter 照存。现垃圾形状中性拒绝零落盘。
6. 篡改 verdict（`valid="false"`、垃圾 caps、容器
   initial_status/default_category）崩或照收。现全判定，
   假 valid 不建单。
7. 存量坏行（非映射行、容器 reporter、垃圾 history）崩
   list/get/transition 且 secret 骑行读面。现读面清洗
   跳过坏行，写面保留 raw 存量行不删；容器 id/status
   不回吐。存储文件 16MiB 有界读。

验证：守卫先红 4 后绿 4；回归 ticket+dual support-ticket+
confirm-check 10 passed（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机、真账号。
