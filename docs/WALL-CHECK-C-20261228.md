# WALL-CHECK-C 2026-12-28 墙面核查续批

范围：墙残留保留/同形/joiner/填充身份与读面无界键扫描；
wall 首批/b 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/wall_value.py`（保留判定委托
`approval_value._reserved_identity`，同形委托
`path_value.mixed_homoglyph`，隐形填充委托
`principal_names._INVISIBLE_FILLERS`），不另立副本。前任
wall-check-c 停线 claim 由本线接管 release 后重 claim。

## 真缺陷与修复

1. **保留占位/命名空间前缀照骑**：`null`/`none`/
   `undefined`/`n/a`（含全角/大小写）与 `human:`/`agent:`/
   `bot:`/`user:`/`owner:` 照作负责人/创建人/条目，与裸
   身份并存。现委托 approval 保留权威同判拒绝；
   `null corp` 保留。
2. **同形第二身份**：西里尔同形 `аlice` 照作人/条目。
   现混合脚本同形拒绝；纯西里尔 `анна`、`café 团队` 保留。
3. **joiner/包围标记/隐形填充**：joiner 后缀、条目内
   joiner、U+20D0 包围标记、盲文空白/Hangul 填充/对象
   替换照骑。现拒绝；人名内嵌 ZWNJ（真名）保留。
4. **读面无界键扫描**：2 万未知键/10 万字键整段
   shadow_fold 扫描才呈现九字段。现未知键不复制、影子
   检查有界（键长 ≤64、至多 128 次），已知字段照读，
   影子重复字段仍整行拒绝。

## 验证

守卫 `tests/test_wall_check_c_20261228.py` 先红 3 后绿 3；
窄回归 wall 三批+record-c/space-c/company-c/member-g
**24 passed**（`--noconftest` 高载标注，终态以 CI 为准；
稀疏树须含 sidecar，否则 pagination 判定 fail-closed
1 条致旧墙测试假红，已实证）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：保留占位/
命名空间前缀/同形负责人与条目今后拒绝，存量此类行读面
负责人读空、条目不呈现。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
