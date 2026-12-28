# AVATAR-CHECK-F 2026-12-28

范围：头像残留命名空间/别名/编码/影子字形形状。首批/b
双引擎/c mascot exact/d NFC 影子/e NFKC 影子+保留+前缀
垃圾行、mascot-check-b/c、profile-d/e 已判定面未重做。
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/mascot_value.py`，保留/命名空间委托
`principal_names.reserved_principal_identity`、Windows
别名茎委托 `path_value`，不另立副本；profile 头像面
（name/registry/avatar URL 段）同判，本地三前缀保留表
已删改委托。24 家嘲讽常开，本批还账点：头像身份还能
被命名空间/别名冒充、secret 换分隔符就进 detail。

## 真缺陷与修复

1. **命名空间/保留第二身份**：`agent:`/`bot:`/`space:`/
   `owner:`/`system:`/`company:`/`user:`/`admin:`（含
   `agent/alice`、`human/alice`、`agent.alice` 分隔拼写）
   与保留占位 `null`/`none`/`undefined`/`n/a` 照作
   agent/avatar id、payload 键、Bot name、registry
   space/parent，与裸身份并存——审批/预算/成员面早已
   拒绝。现拒绝；`llama3:8b`/`read:docs`/café/中文保留。
2. **Windows 别名/路径身份**：`CON`/`con.txt`/`nul`/
   `COM1`/`lpt9.log`、尾点 `alice.`、斜杠 `a/b`/
   `../alice`、设备流 `CON:ads`、默认流 `alice::$DATA`、
   双/边缘冒号照骑。现拒绝；`console`/`auxiliary`/
   `1.0`/`mary-ann` 保留。
3. **百分号编码影子**：`alice%3aads`/`%2e%2e%2falice`/
   `alice%2fbob`/`human%3aalice`/`alice%00bob`/双重编码
   照骑 id 与 persist 段。现拒绝；`100% coverage` 保留。
4. **影子字形**：私用区/未分配/包围标记、行首组合标记
   照骑 id/detail/payload 字符串/persist 段/avatar URL
   段。现拒绝；café/中文保留，内部组合标记保留。
5. **分隔拆分 secret**：`s_k-`/`sk@-`/`sk#-`/`s.k-`/
   `sk_-`/`ghp/.`+token 绕过扫描骑 id/detail。现分隔
   紧缩/折叠同判（预筛先去分隔符）；`docs/guide: intro`
   保留。

## 验证

守卫 `tests/test_avatar_check_f_20261228.py` 先红 5 后绿
5 passed。窄回归与 ruff/premerge 结果见 journal
（`--noconftest` 高载标注，终态以 CI 为准）；tests 零删除。
首个 worktree 被他线共用改动丢失，移新树重做，他线
文件未碰。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：命名
空间/别名/编码/影子字形头像身份今后拒绝，存量此类行
读无效。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
