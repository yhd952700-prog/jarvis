# PERMISSION-CHECK-J 2026-12-28

权限残留 QP/表意句点/Unicode 连字符第二身份、编码
保护决定/键丢失、编码 evaluation 影子键、编码重复
denied grant 被忽略、编码声明藏保留操作；permission
a-i 已判定面未重做，探针只临时目录先实证全中。判定
归唯一权威 `src/common/permission_value.py`，解码委托
threat `_decode_encoded`，不另立副本。24 家嘲讽常开
到变态真狠，本批还账点：deny 换个编码拼写就丢、
编码重复 denied 旁 granted 照放行。

## 真缺陷与修复
1. **QP/变体标点第二身份**：`alice=20bob`/
   `alice。bob`/`alice‐bob` 照作 id/actor/名，
   `pay=5finvoice`/`pay。invoice` 照作工具/操作，与
   裸名并存。现拒绝；`alice.bob`/`mary-ann`/café/
   `AT&T`/`memory.search` 保留。
2. **编码保护决定/键丢失**：`den%79`/`den=79`/
   转义 deny、`del%65te: deny` 读空，实体拼写 i 批
   已折、百分/QP/转义未折。现解码读真词；编码
   auto 永不放行。
3. **编码 evaluation 影子键**：`allow%65d: false`
   旁 `allowed: true` 照读 allowed。现拒绝整份。
4. **编码重复 denied 被忽略**：`fil%65: denied`
   旁 `file: granted` 被廉价预筛跳过、grant 照立。
   现编码重复同判 denied，编码拼写永不 grant。
5. **编码声明藏保留操作**：`paym%65nt`/`paym=65nt`
   声明扫描读无保留操作降级 read。现声明文本附
   解码变体供只升级扫描。

## 验证
守卫 `tests/test_permission_check_j_20261228.py` 先红
5 后绿 5；窄回归 permission j/i/g/e/27/26 35 passed
（`--noconftest` 高载标注，终态以 CI 为准）；
permission_center 稀疏树缺 dual_engine 基线红/错，
非本批引入；ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：QP/变体标点身份今后
拒绝，编码 deny/ask 今后读真词，编码 auto 不放行。
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。
