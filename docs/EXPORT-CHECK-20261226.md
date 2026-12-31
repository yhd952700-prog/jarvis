# EXPORT-CHECK 20261226

范围：便携导出残留面。document-check 已覆盖文档生成/管理、
backup/download 已覆盖各自面、audit export 已 legalhold/
audit-check-b 硬化，未重做；本批查 portable_export 服务
组装/落盘/ZIP + 审计摘要采集，探针先实证。

判定唯一权威 `src/common/export_value.py`，旗标/计数/单行
文本委托 upgrade_value/capability_value，能力列表委托
memory_value；凭据哨兵与文件名排除清单不变。

真缺陷（探针先实证）：
1. 数据源裸串逐字拆/非 dict 行 AttributeError 崩（memories/
   knowledge/bots/tasks/files/usage.by_key_owner/audit.events）。
   现行表/映射形状判定 ValueError fail-closed。
2. 文件路径 `../../evil.txt` 原样入包，ZIP 与落盘双穿越；
   重复路径静默覆盖且 manifest 计数造假。现相对路径判定
   （拒绝对/盘符/../空段），重复判错。
3. 整数 content `bytes(5)` 造假零字节；`include_files="false"`
   真值读带上文件。现内容只认 bytes/str，只有真 True 带文件。
4. 容器 principal repr 进 manifest；记忆 token 键骑行；
   NaN 写成非法 JSON。现 principal 单行判定读空、敏感键
   （含 cookie/authorization/session）剥离、严格 JSON。
5. Bot 配置 tuple 内凭据不递归骑行、cookie/authorization
   字段不剥；能力裸串逐字拆。现 tuple 同递归、正则扩围、
   能力裸串是一个能力。
6. usage calls="banana" int() 崩、审计事件容器字段 repr
   进 Markdown。现计数/文本判定。
7. 落盘 stamp 穿越逃出目标目录；已存在导出目录在失败
   清理时被 rmtree 删除先前完整包。现 stamp 判定、已有
   目标拒绝且永不触碰、只清本轮半成品。

验证：守卫先红 8 后绿 8；回归 portable_export 19 passed
（--noconftest 高载如实标注，终态以 CI 为准）。
存量坏行不回写（删数据待 Hughes 批）。
