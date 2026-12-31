# KNOWLEDGE-CHECK-D 2026-12-27

范围：knowledge 双引擎契约适配残留面（abstention/chunk/
filetype/gate envelope/build/unwrap/client/sidecar/judge）。
knowledge-check/b/c、sweep2、bound-scope、TS 判定核心未
重做，探针先实证。abstention 原经 contract.py 中央面，
本批在本模块判定接线，未动其余 19 个 contract 使用者。

唯一权威扩 `src/common/knowledge_value.py`
（judged_knowledge_space/method/params、
knowledge_error_parts，委托 failure_value）。

真缺陷与修复：
1. 容器 space secret repr 进 IPC 信封、十万字 space 照收。
   现只认有界单 token，垃圾读 global_legacy。
2. unhashable method 崩、未知 method 回吐、裸串 params 崩、
   secret 键 params 骑行。现全判定 fail-closed 中性报错，
   缺/垃圾 Space 仍 MissingSpaceError。
3. 非映射 response 崩 unwrap、容器 error repr 回吐、拒绝
   params secret 骑行。现中性判定，真 TS 拒绝仍 typed
   带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   零触达，malformed fail-closed；judge() params 同判定。

验证：守卫先红 13 后绿 13 passed；回归 knowledge
guards+b+c+四双引擎套件 29 passed（--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机、真账号。
