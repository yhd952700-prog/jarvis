# SEARCH-CHECK-B 2026-12-26 搜索核查续

范围：query/filter/vector/chunk/research 既有判定之外的搜索
入口残留面——会话搜索、企业知识库搜索/列表、记忆后端搜索
（Mem0 + 内存）。前批 search-check 被执行风险拦截未做，本批
续做。探针先实证。新唯一形状权威 `src/common/search_value.py`
（limit 委托 limit_value、offset 委托 query_value）。

## 真缺陷与修复

1. **垃圾 principal 放大为全账号搜索**：会话搜索 principal 为
   list/数字时归一成空串、再读 None，owner 条件变 `1=1`，
   跨账号会话全进结果。现垃圾 principal fail-closed 空结果，
   只有显式 None 保留旧全账号口径。裸字符串
   known_principals 逐字拆（"alice" 回填归属给 a/l/i/c/e
   账号），现是一个账号、垃圾项丢、封顶 1000。
2. **会话搜索入口崩**：query 容器 `.strip()` 崩、limit/offset
   垃圾 `int()` 崩、offset 巨值进 SQLite、代理字符/超长
   query 进绑参。现 query 判定读空、limit 钳 1..200、
   offset 钳 [0,1000000]。
3. **企业知识搜索开关/分数**：`include_expired="false"` 真值
   包含过期文档（列表路径同病，可见性拼装统一判定）；
   category/project 容器崩或进 SQL 绑参；top_k 垃圾崩；
   min_score NaN/字符串。现 query/category/project 垃圾
   422、开关只认真 True、top_k 钳 1..50、min_score 有限
   钳 [0,1]。文档列表 q/limit/offset 同判定。
4. **记忆后端搜索**：内存面 query 容器崩、空 query 返回全部、
   limit 负数切片、垃圾 content 崩整表；Mem0 面垃圾
   query/user/tier 照发上游、filters 容器崩、结果非 dict/
   坏行崩整表、归属不后核。现垃圾零上游调用空结果、
   limit 钳制、坏行跳过、user/Space 精确后核、from_mem0
   标量清洗（垃圾 id/content/tier 整行拒绝）。

## 验证

守卫 `tests/test_search_check_b_20261226.py` 先红 5 后绿 5
（`--noconftest` 高载标注）。回归 memory/query/enterprise
本地红为既有环境：`--noconftest` 丢 conftest 的
MEMORY_PERSIST_DIR 隔离（4 红）、本地 venv 缺 regex 分词
依赖（enterprise 11 红），终态以 CI 为准。

## 登记残留

- 存量坏行不回写清洗（删数据待 Hughes 批）。
- include_subcategories 传 1 等非 True 值现读 False
  （收窄 fail-closed，网关 bool 口径不变）。
- 未验：CI 终态、全量 conftest、常驻旧树、真 Mem0 账号、
  真 tantivy 会话索引（Hughes 安装后自己接通）。
