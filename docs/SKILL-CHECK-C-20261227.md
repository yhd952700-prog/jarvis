# SKILL-CHECK-C 20261227

技能残留 exact/secret/无界形状续批 c。skill-check a/b
（记录清洗/flags、binding/library 信封与 verdict）、
skillstore（身份键对账/坏行变更）、metadata-b 已判定面
未重做。探针只临时目录、假 secret，先实证全中。

## 真缺陷与修复

1. **record 适配信封未判定**（binding/library 已判定、
   本面漏）：容器 space repr 进 IPC、巨型/secret space
   骑行、unhashable method 崩、未知 method 回吐、裸串
   params 崩、secret params 骑行、非映射 response/error
   崩 unwrap 且容器 error repr 回吐、transport/sidecar
   异常原文回吐、垃圾信封触 sidecar、非映射 outcome
   崩、judge 裸 dict(params) 崩。现 judged_skill_* 唯一
   权威判定（secret 形 space 拒），垃圾零触 sidecar，
   异常只报类型名，真 TS refusal 保持 typed、params 清洗。
2. **store verdict 回填未判定**：keep=[-1] 回绕末项、
   keep=[999] 崩、垃圾 outcome 读 ok、replay ref=999 崩、
   非映射 verdict 崩。现 `record_verdict_or_none` 唯一
   权威只认与 staged facts 一致的 exact TS 形状（十 op
   全覆盖），垃圾 fail-closed 不落盘；replay ref 越界
   中性拒绝。
3. **事实键 token 被 params 清洗当 secret 名删**：判定
   params 后等值 token 全丢、去重失效（真 TS 实测
   keep 只剩首项）。事实键 token/target_token 改名
   code/target_code（store/TS/判定同步，同 binding
   口径），合法去重/冲突/查找恢复。

## 验证

守卫 `tests/test_skill_check_c_20261227.py` 先红 4 后绿
4 passed；窄回归守卫+skill-check a/b+skillstore
17 passed（`--noconftest` 高载标注，终态以 CI 为准）；
真 TS oneshot 合法全阶段通（normalize/create/find/
conflict/update_package/set_enabled/delete）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号技能库。
