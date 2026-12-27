# EXPORT-CHECK-F 20261227

范围：导出残留面（ModelRegistry.export_registry +
AvatarStateEngine.export_state；两者的导入面已判定、导出面未判定）。
export a–e/portable/org/distill/employee/audit/finance/health/GDPR
已判定，未重做；探针先实证。

判定委托既有唯一权威：模型行 `reload_value.clean_model_row`
（导入同一权威）、敏感键清洗 `export_value.clean_export_value`、
路径 `export_value.judged_export_path_or_none`（委托
mascot_value.persist_path_or_none）、头像 id/seq/epoch/detail/
activity `mascot_value`，不另立副本。

真缺陷（探针先实证）：
1. 注册表导出 asdict 原样落盘：容器 description 含 api_key
   明文进文件、NaN/inf 写成非法 JSON、裸串 capabilities、
   eval_metrics 容器/无穷照收。现精确 ModelMetadata 行经
   clean_model_row 清洗、垃圾行跳过、严格 JSON、原子写。
2. 注册表坏行/裸串 _models 崩导出，容器 path 崩且可能
   repr 骑行，目标父目录不存在崩。现坏行跳过、裸表读空、
   路径判定中性拒绝、原子写建目录。
3. 头像 export_state 原样回吐：篡改 next_seq/last_event_id/
   run_id 容器 secret 骑行，detail api_key/嵌套 token/
   password 明文导出且浅拷贝活别名毒化存量，inf/NaN
   epoch/截止非法 JSON。现全字段判定、detail 敏感键剥离
   深拷贝、activity 判定。
4. 头像坏 agent/字符串 state/裸串 agents 崩导出，裸串
   seen_event_ids 逐字拆，混合类型 seen sorted 崩。现坏行
   跳过、合法字符串状态/任务状态归一、裸表读空、seen 只认
   判定 id 去重排序。

验证：守卫先红 5 后绿 6 passed；回归导出 a–f 36 passed、
avatar-check+reload 10 passed（--noconftest 高载标注，终态
以 CI 为准）；ruff F,E9 净。
存量坏行不回写不删（删数据 Hughes 已批，须备份+清单+
CI 绿轮）。
