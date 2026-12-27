# PORTABLE-CHECK 20261226

范围：便携残留面（`gateway/data_portability` 采集/Markdown/CSV/
组包 + `portable_export/sentinel` 哨兵）。export-check 已覆盖
portable_export 服务组装/落盘、import-check 已覆盖知识/记忆
回导，未重做；本批查个人导出采集与哨兵形状，探针先实证。

判定唯一权威 `src/common/portable_value.py`，通用判定委托
export_value/import_value/capability_value。

真缺陷（探针先实证）：
1. `_json_bytes` NaN 写非法 JSON、token 键骑行。现严格 JSON
   清洗（敏感键剥离、allow_nan=False）。
2. `_iso_from_epoch` inf/巨值 OverflowError 崩、bool 读 epoch 1。
   现有限有界判定读空。
3. Markdown 渲染器（会话/记忆/员工/目标/知识）垃圾行
   AttributeError 崩、裸串 tags/能力逐字拆、容器 repr 骑行、
   stats 非 dict 崩。现行/文本/标签/计数判定。
4. 知识/企业知识分页 total="banana"/inf int() 崩整包、rows
   裸串/垃圾行崩、chunks 裸串逐字拆。现分页/chunk 判定。
5. `collect_bots` 只剥顶层 key/token/secret，嵌套 config
   api_key/password 骑行；非文本键崩；无归属 Bot 默认带走。
   现递归剥凭据键、显式归属本人、monkey 等正常键保留。
6. `_usage_csv` 裸串/垃圾行崩、容器计数 repr 进 CSV、NaN
   骑行。现行/计数判定。
7. 他人数据 tripwire 垃圾行/authorization 非 dict 崩。
   现判定 fail-closed（垃圾授权读他人数据混入）。
8. 凭据文件名启发式漏 credentials/token/password/secret/
   api_keys/cookies；工作区符号链接可指向区外文件跟随带走。
   现扩围 + 符号链接文件/目录一律跳过记 symlink。
9. 哨兵 `scan_bytes` str/int/None 崩 AttributeError（崩即
   导出 500 而非 fail-closed 中止）、category/relpath 容器
   repr 进错误信息。现 str 可扫、不可扫描垃圾判命中、
   类别/路径单行判定。
10. `build_export_archive(include_files="false")` 真值读带上
    文件、`archived="false"` 计入归档、files 路径 `../`
    原样入 ZIP。现旗标/路径/内容判定，穿越判 ValueError。

验证：守卫先红 8 后绿 8；回归 data_portability +
portable_export + export/import 守卫 38 passed，e11 导出 +
five23 Space 门 15 passed（--noconftest 高载如实标注，
终态以 CI 为准）。
存量坏行不回写（删数据待 Hughes 批）。
