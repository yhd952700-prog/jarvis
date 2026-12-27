# SKILL-CHECK-B 20261227（技能绑定/库残留面）

范围：双引擎 skill binding + skill library 两适配
envelope/build/unwrap/client/sidecar/judge + 两调用方
verdict 回填。SkillStore（skill-check）、skill dependency
verdict（dependency-check-b）、draft/frontmatter/metadata/
manifest/catalog 已判定面未重做，探针只临时目录、假
secret 先实证两适配全中。

## 真缺陷与修复（判定扩唯一权威 `src/common/skill_value.py`）

信封判定委托 `failure_value`，不另立副本；TS 核心不动。
verdict 判定只认 TS 真发精确形状且与 staged facts 一致，
垃圾中性 contract 拒绝 fail-closed，不成第二判定路径。

1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现有界单 token，垃圾 envelope 读
   `global_legacy`，垃圾 build Space 拒绝。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃；params 清洗会截断/成环/过深
   时 fail-closed，不判半份事实表。
3. 非映射 response/error 崩 unwrap、容器 error repr 回吐、
   refusal secret params 骑行。现中性判定，真 TS 拒绝仍
   typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   零触达 sidecar，malformed fail-closed。
5. **绑定 verdict 回填未判定**：`indices=[-1]` 回绕
   （rename 改错员工实证）、`removed=999` 假计数、
   `empty="false"` 真值读空、额外 secret 键骑行、非映射
   verdict 崩。现十 phase 全与事实对账（排序/去重/首命中/
   backfill/keep/removed/gate），垃圾零触行 fail-closed。
6. **库 verdict 回填未判定**：`include=["false"]` 照纳入、
   categories `id=-1/count=999` 假数、`cmp=999` 假比较、
   垃圾 slot 静默读 general、catalog 负 record_index/
   假 update_status。现五 phase 全与事实对账（slot/filter/
   categories 计数排序/版本段比较/catalog 状态），垃圾
   fail-closed。

## 验证

- 守卫 `tests/test_skill_check_b_20261227.py` 先红 4 后绿
  **4 passed**。
- 窄回归守卫+skill-check **9 passed**、dependency-check-b
  **30 passed**（`--noconftest` 高载标注，终态以 CI 为准）。
- 合法真 TS（oneshot 注入）绑定 list/employees/skills/
  binding/bind backfill/rename/unbind/remove 与库 display/
  filter/categories/compare/catalog 空目录全通。
- 全量 conftest 双引擎回归高载 OOM 被杀，如实未终态。
- ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；skill record/usage/draft-review
适配信封面未本批。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
