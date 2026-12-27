# FILE-CHECK 2026-12-27

判定收归新唯一权威 `src/common/file_value.py`（文本委托
catalog/sanitize、角色词表委托 company_space.roles）；
filename/trash/restore/hash 已判定面未重做。探针先实证。

## 真缺陷与修复
1. **假 space_id**：`valid_space_id(123/True)` 经 str() 读真。
   现只认真文本安全形。
2. **容器 role 可写**：membership role 容器 str() repr 骑行且
   != viewer 被当可写 member。现只认词表，垃圾 fail-closed
   （缺失/空仍历史默认 member）。
3. **假 owner**：`is_root="false"` 真值 + 裸串 subtree 逐字拆，
   space owner "a" 可借 alice 子树读 owner。现旗标只认真 True、
   裸串一个 principal；legacy 旧区守卫同口径，垃圾 owner 拒。
4. **存量行骑行/毒化**：caller_spaces 容器 name/company/role
   repr 上屏、非 dict 行毒化整表；owner_space_ids 容器 owner、
   int binding 造假 id、坏行毒化；space_owner 容器 repr。
   现逐行判定跳过、标签清洗、好行保留。
5. **parse 穿越/绕过**：`accounts/../shared` owner=".." 照返；
   反斜杠 spaces 路径不识别绕过 Space 解析。现 owner 单分量
   判定、反斜杠归一、容器 rel 不识别。
6. **迁移旗标/manifest**：dry_run/include_public="false" 真值；
   manifest 裸串逐字拆成文件名落盘；显式 store 迁移时 owner
   归属却查全局 store。现旗标只认真 True、manifest 只认真
   文本 list、归属查同一 store。
7. **回滚穿越**：owner/space_id 穿越、area 垃圾照执行复制并
   删映射。现身份/area 判定拒绝，零删除。
8. **files 入口**：`_normalise_rel_path`/`_safe_owner` 容器
   str() repr 当路径/账号。现判定中性 404。

## 验证
守卫先红 6 后绿 6；回归 guards+space isolation/migrate/
surface 39 passed，1 红为本地缺 regex 既有环境
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

## 残留
存量坏行只跳过/清洗不回写不删（Hughes 已批删坏行，须
备份+清单+CI 绿轮，本线未删）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
