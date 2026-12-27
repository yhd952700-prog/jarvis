# 主体核查续批 e（2026-12-27）

范围：主体残留面——`principal_names` 权威 evil 子类形状、
skill_bindings bind actor、deletion_proof 签发/验证
actor/principal/space。前批（归一/写面/可见集/审批 actor/
key_limits/skill_learn/observe/world/workflow/policy）已判定面
未重做，探针只临时目录先实证。

## 真缺陷与修复（唯一权威 `principal_names`）

1. 权威 evil 子类：evil str 子类 strip/casefold/startswith
   钩子崩 `principal_or_none`/`normalize_principal`/
   `is_reserved_role_principal`/`principals_or_empty`/
   `principals_list_or_none` 且 secret 外抛；evil list
   `__iter__`/`__len__` 同。现 exact 拷贝（`str.__str__`/
   unbound list/tuple 切片）钩子不跑，垃圾迭代器 fail-closed
   读空不抛。
2. skill_bindings：容器 actor `str()` repr（含 secret）截断后
   落 `created_by`，`role:admin`/换行 actor 照存，
   `human:alice` 未归一。现 actor 走 `principal_or_none`，
   垃圾读空进 gate unknown，human: 归一。
3. deletion_proof：容器 actor secret repr 进签名回执与审计
   actor，`role:admin` principal 照收，容器 space repr
   骑行，human: 未归一，换行 principal 照收；验证面
   repr 等值冒充主体匹配。现签发 actor/principal 走
   `principal_or_none`、space 走 `judged_space_id_or_none`，
   垃圾读空；验证两边同判定比对，垃圾永不匹配，空白
   未绑定口径保留。

## 验证

守卫 `tests/test_principal_check_e_20261227.py` 先红 3 后绿 3；
回归 principal a–e + normalize sweep 27 passed / 5 红 1 error
为稀疏树缺 sidecar 既有环境（stash 对照同红，`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗读面不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar、Windows 真机、真账号。
