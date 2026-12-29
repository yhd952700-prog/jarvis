# PERMISSION-CHECK-K 2026-12-28

权限残留新形状；a–j 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/permission_value.py`（变体委托 catalog、overlay 委托 principal、同义词 secret 委托 compliance、PII 委托 redaction，不另立副本）。

## 真缺陷与修复
1. 变体/overlay 第二身份：`alice•bob`/`alice⦂bob`/`pay•invoice`/组合覆盖线照骑 id/actor/name/tool/operation；包裹/变体尾 name（`[alice]`/«alice»/`alice•`）；同义词命名空间 tool/operation（`subject:`/`login:`/`chief:`/`human•`，`file:read`/`memory.search` 保留）。
2. 同义词 secret/PII 照骑：`magic_link`/`invite_code`/`reset_code`/`verification_code`/`session_token <v>` 与标注身份证/手机号照骑 title/detail/description/name/actor；`password manager`/`token count is 3`/裸邮箱 id 保留。
3. 包裹/leet 规则丢 deny：`[deny]`/`deny。`/`d3ny` 决定与 `[delete]`/`delete。`/`d3lete` 键读空，现保护面折叠读真，`[auto]`/`@uto`/影子 auto 键永不放行；已知 reserved/sensitive 保护规则不被垃圾保护填充吃帽藏住。
4. 包裹 grants denied 被忽略：`[file]`/`[read]` denied 旁 exact granted 照放行，现同判 denied，包裹 granted 永不 grant；leet/包裹 evaluation 旗标键（`allow3d`/`[allowed]`）旁 exact 读 allowed，现拒绝，影子键扫描不再被垃圾前缀截断。
5. 声明/垃圾前缀藏真行：`paym3nt`/`[payment]`/`payment。` 声明不归一、2000 填充藏 payment、10001 垃圾 id 藏 alice，现影子词归一+宽扫。

## 验证
守卫 `tests/test_permission_check_k_20261228.py` 先红 5 后绿 5；窄回归 k/j/i/g 21 passed（`--noconftest` 高载标注，终态以 CI 为准；e 批稀疏树缺 permission_center 未跑如实）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。途中磁盘配额满，回收已合并干净旧美化树 b223 后恢复。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：上述拼写今后拒绝/保护面读真，影子 auto/granted 永不放行。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
