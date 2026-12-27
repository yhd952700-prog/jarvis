# CURATED-CHECK 20261226

范围：精选记忆残留面。memory-check c 已判定 bounded_memory 条目形状，
不重做；本批查工作台精选端点读形状 + curated_patch 结果形状。探针先实证。

## 真缺陷与修复（新唯一权威 src/common/curated_value.py，委托 memory_value）
1. 容器/数字/带空格控制符 space_id 被 str() 成 repr 当 Space 照用
   （隔离垃圾、敏感字段骑行），非 dict bot 崩 AttributeError。
   现只有真文本身份才算 Space，垃圾 422 fail-closed。
2. _curated_view 裸串 entries 逐字拆、容器 entries 崩 join、
   垃圾 bot_id/space_id 原样回吐。现 entries 清洗计数、ids 垃圾读空串。
3. GET curated-memory 的 ValueError 未接（写面接 422、读面 500）。
   现读面同写面 422。
4. curated_patch 只判 replacement 碎片：跨 patch 边界拼出的注入形
   结果条目照存、patch 成与既有条目重复照存（add 两者都拒）。
   现结果条目整体判 delimiter/扫描/重复，拒绝不落盘。

验证：守卫先红 4 后绿 5；curated 窄回归 7 passed（--noconftest 高载
标注，CI 终态为准）；hermes_ports 9 红为本地缺 frontmatter 既有环境，
非本批面。存量坏行不回写（删数据待 Hughes 批）。
