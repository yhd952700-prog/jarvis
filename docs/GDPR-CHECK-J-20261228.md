# GDPR-CHECK-J 2026-12-28

范围：GDPR 残留大小写存量身份/类别、覆盖线/变体存量
身份/类别、变体分隔影子词表、孤影子 details 键；
gdpr 首批/b/c/d/f/g/i（e/h 停线）、privacy/compliance/
consent 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/compliance_value.py`
（覆盖线/变体触发委托 principal/catalog、折叠委托
memory recall、影子词委托 retention），不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
大小写存量擦不掉、变体分隔风险读 medium。

## 真缺陷与修复

1. **大小写存量身份/类别擦不掉**：`Alice`/`ALICE`
   存量行访问/擦除 alice 全 miss，`Profile` 类别
   scope=["profile"] 擦不掉，scope 列表三拼写三份。
   现 stored/scope/category key 规范 casefold，gdpr
   比较同折；注册大小写 uid 仍达裸存量行。
2. **覆盖线/变体存量不解析**：组合覆盖线身份、
   `alice•bob`/`alice⁄bob`、覆盖线类别存量行解析
   到无人/无类别。现触发委托 principal/catalog、
   折叠委托 memory recall 解析到裸名/裸类别；
   café 重音拼写保留，不做重音合并；命名空间
   变体冒号行不折丢命名空间，rest 单独折。
3. **变体分隔影子词读错**：`h•igh`/`h⁄igh` 风险
   读 None/medium 藏 pending 通知，`with•drawn`
   同意读未答。现影子候选委托 retention
   shadow_word 读真词，垃圾仍 None/medium。
4. **孤影子 details/text-dict 键照骑**：`[name]`/
   `name•`/`«name»`/`(name)`/`name。` 单独照骑
   第二字段拼写，旁 exact 重复早已拒绝。现整份
   拒绝/text-dict 读 None；敏感/secret 影子键保持
   剥离契约，name/my-key/café/token_count 保留。

## 验证

守卫 `tests/test_gdpr_check_j_20261228.py` 先红 4 后绿
4 passed；窄回归 gdpr 首批–d+f+g+i+j 与 compliance
d/g（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行读面解析合并/清洗不回写不删（Hughes
已批删，须备份+清单+CI 绿轮，本线未删数据）。部署
注意：大小写/覆盖线/变体存量行今后按裸名访问擦除，
变体分隔风险/同意词今后读真词，孤影子 details 键
今后拒绝。如实未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
