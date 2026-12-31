# EXPORT-CHECK-B 20261226

范围：组织导出残留面（`gateway/org_export` 组包/认领清单/
认领核心 + 共享授权单篇分页）。export-check 已覆盖
portable_export 服务、portable-check 已覆盖个人导出采集、
capability-check 已覆盖导出授予本体，未重做；本批查组织
导出形状，探针先实证。

判定唯一权威扩 `src/common/export_value.py`
（judged_export_accounts/reason/rows_lenient），身份委托
judged_principal，计数委托 judged_export_count。

真缺陷（探针先实证）：
1. accounts 裸串 "alice" 逐字拆 a/l/i/c/e，子树含单字母
   账号时跨账号放大导出；重复账号文档双计。现裸串是一个
   账号、去重，请求含垃圾条目拒绝绝不扩大到子树全部。
2. 容器 principal/reason repr 进 README/manifest/审计
   （含 token 字段）；reason 换行伪造 README 行。现身份
   单行判定读空、理由控制字符折空格单行有界。
3. 容器 subtree/accounts str() 化 repr 身份自洽照导出。
   现子树垃圾丢弃、请求垃圾 403。
4. 账号 a/b 与 a-b 安全名撞名，ZIP 重复条目静默覆盖。
   现撞名加后缀，条目唯一。
5. 员工/目标/知识垃圾行拖垮整账号有效行静默读 0；
   total="banana" int() 崩；容器 title/text repr 骑行。
   现行表宽容判定跳垃圾留有效、计数/文本判定、敏感键
   清洗。
6. 认领清单垃圾行 AttributeError 崩、容器 goal_id/name
   repr 进响应。现跳无有效 id/name 行，字段判定。
7. 认领 kind/item/owner 容器 str() 化可匹配 repr 行；
   _item_space_id 容器候选 repr 查绑定。现全判定，
   容器读空拒绝。

验证：守卫先红 7 后绿 7；回归见 journal
（--noconftest 高载如实标注，终态以 CI 为准）。
存量坏行不回写（删数据待 Hughes 批）。
