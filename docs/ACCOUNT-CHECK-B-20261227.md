# 账号核查续批 b 2026-12-27

范围：账号树纯逻辑残留面（`src/kernels/identity/_accounts.py`
树遍历/投影/借 Key 判定）+ Paperclip account-handle 门。
2026-12-26 科目核查（财务账本）、invite/owner 批（存量行、
一次性码、grant 集合、public_member 投影）、lock-check-c
（account_settings 开关）已判定面未重做。探针先实证。

## 真缺陷与修复

判定走既有唯一权威（`principal_names.principal_or_none`、
`identity_value.permissions_or_empty`、`profile_value` 单行），
不另立副本：

1. `tree_view` 裸串 permissions 逐字拆成单字授权展示、容器
   条目 sorted 崩、容器 principal/status/created_at 骑行；
   parent 环无限递归 RecursionError；垃圾 root 崩/骑行。
   现与 public_member 同口径判定投影，环终止，垃圾 root
   读空树。
2. `subtree_of`/`account_path`/`can_manage`/`is_direct_child`/
   `grant_decision`/`revoke_decision`/`detect_cycles`/`roots`
   对不可哈希 principal 与篡改非节点行直接崩。现判定节点图
   （只认真 AccountNode + 合法规范 principal，键名不一致/
   重复行不合并）fail-closed。
3. `can_manage` 根特权只看 parent_id=None：篡改行 parent
   为 None、root_id 指向他人树即可管该树。现根特权须
   root_id 与本人一致。
4. `can_borrow_key` 两垃圾身份相等即 True（`""`/`None`/
   相等容器自借 Key）。现只认真实规范 principal 本人
   （human: 拼写归一同体）。
5. account-handle 门只认字面 False：`enabled="false"`/0/[]
   照常运行校验器。现只有 None（env/默认）或真 True 开门。

残留：grant/revoke 决策只判 actor 作用域、target 存在性由
调用方管（既有契约，未改）；存量坏行只清洗不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。

## 验证

守卫 `tests/test_account_check_b_20261227.py` 先红 5 后绿 5；
回归 invite-b+owner-c+account-20261226 共 23 passed，
2 红为稀疏树缺模块（stash 前后同红，`--noconftest` 高载
标注，终态以 CI 为准）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
