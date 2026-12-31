# Page check 2026-12-27

范围：页面残留面——分页双引擎契约适配（envelope/build/unwrap/
client/sidecar/judge）+ paginate 形状。浏览器页面形状
（browser-check-b）、TS 判定核心未重做。探针先实证。

## 真缺陷与修复

判定唯一权威 `src/common/page_value.py`（委托 failure_value）：

1. 容器/十万字 space repr（含 secret）进 IPC 信封。现只认有界
   单 token，垃圾读 global_legacy，build 垃圾 Space 仍
   MissingSpaceError。
2. unhashable method 崩、未知 method 原样回吐、裸串 params 崩、
   secret 键 params 原样进请求。现全判定 fail-closed 中性报错，
   secret 键丢弃。
3. 非映射 response 崩 unwrap，容器 error name/message repr 回吐、
   拒绝 params secret 骑行。现中性判定，真 TS 拒绝仍 typed 带
   reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封触达
   sidecar、非映射 outcome 崩。现只留类型名，垃圾零触达，
   malformed fail-closed；judge() params 同判定不裸 dict()。
5. paginate 裸串逐字拆、None 崩，truncated="false" 读 True，
   核心异常原文回吐。现形状判定、truncated 只认真 bool、
   异常只留类型名。

验证：守卫先红 5 后绿 5 passed；回归 pagination spec 6 passed，
dual pagination 6 红为稀疏树缺 sidecar/ 既有环境
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
如实未验：CI 终态、全量 conftest、常驻旧树、真 sidecar 判定、
Windows 真机。
