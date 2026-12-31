# 主体核查续批 d（2026-12-27）

范围：主体残留面——workflow 审批建单/列表可见性/决定/删除失效
处置 actor 与 owners、gateway policy 令牌 subject。前批（归一/
写面/可见集/审批 actor/key_limits/skill_learn/observe/
world_interface）已判定面未重做，探针先实证。

## 真缺陷与修复（唯一权威 `principal_names`，扩 `principals_list_or_none`）

1. 建单：`approvers="alice"` 逐字拆成单字名单；容器 approver
   secret 进 approvers_json、容器 submitted_by 绑参崩、
   `role:admin` owner 照落。现 approvers/submitted_by/owner/
   proposer 全判定 canonical，垃圾中性 StoreError 零回吐；
   决策单同口径。
2. 列表可见性：`owners="alice"` 逐字 IN 匹配，owner 为 `a`
   的卡对 alice 可见；`approver="human:alice"` 拼写查不到本人
   的单；容器 approver repr 查询。现 owners 裸串是一个、
   approver 归一、垃圾读空 fail-closed。
3. 处置门：容器 actor `str()` 非空过门，`deleted_by`/
   `decided_by` 落 repr（含 secret）；`role:admin` actor 照
   失效；`owners="alice"` 逐字集删掉 owner `a` 的卡；
   decide 容器 decided_by 崩、comment repr 骑行。现 actor
   判定 canonical、owners 判定集、reason/comment 有界判定。
4. 令牌 subject：容器 sub 读 repr 主体、` human:alice ` 原样
   返回、`role:admin` sub 照认人类主体。现 `_human_claims`/
   `admin_claim_ok` 同走 `principal_or_none`，垃圾 401/False。

## 验证

守卫 `tests/test_principal_check_d_20261227.py` 先红 4 后绿 4；
回归 principal b+c+d 12 passed、policy approval API 20 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗读面不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号令牌。
