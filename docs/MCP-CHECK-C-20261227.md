# MCP-CHECK-C 20261227 插件核查续批 c（exact/secret/无界残留）

判定仍归唯一权威 `src/common/mcp_value.py`（secret 形委托
`session_value.secret_shaped_text`）；首批注册/发现/适配器形状、
sweep2 visible/enabled/classify、sweep3 store 锁/bridge 串行/
timeout、b 批 approval_flow 已判定面未重做。探针只临时目录
先实证全中。

真缺陷与修复：
1. **evil 子类造形**：str 子类 `strip()` 把垃圾造 `admin`
   server 名、int 子类造 timeout 30、list 子类迭代造
   `["admin"]` args、dict 子类 `items()` 造 mapping/arguments、
   evil-eq 冒充空 identity/reason、dict 子类空 claim 读已
   执行。现全 exact 类型，钩子永不运行；巨 int timeout
   `10**400` 裸崩 OverflowError，现 bit_length 先判。
2. **secret/隐形骑行**：裸 secret 形 arg 落 servers.json/argv、
   bidi arg/env 值、secret/bidi reason 与 executor result 进
   审批记录。现拒绝/读空（env/headers 凭证值保留 vault 迁移
   与适配器面，只判形状；arguments 值保留机主批准内容，
   secret 形键拒绝）。
3. **重复键/无界**：mapping 规范化重复键 `" A "`/`"A"` 后者
   静默覆盖，现拒绝；兆字节填充 server 名整段 strip 扫描，
   现原始长度先判。
4. **arguments DAG 展开**：12 深共享树在 json.dumps 展开成
   数百 MB，孤 surrogate 照存崩下游 utf-8。现节点+字符双
   预算计共享访问，surrogate 拒绝。
5. **bridge 分类/清单造形**：evil dict `get` 把 purge 工具
   判 read、evil list 造 manifest/build_tools 工具、外部
   description secret/10 万字原样进清单与聊天工具面、schema
   浅拷贝别名、巨 slug。现 exact 容器、工具 islice 512、
   description 判定 `mcp_description_or_empty`（4000/secret/
   隐形读空）、schema 有界判定拷贝、classify 巨 name/desc
   与超预算 schema 一律 write fail-closed。

验证：守卫 `tests/test_mcp_check_c_guards.py` 先红 5 后绿 5；
窄回归守卫+b/sweep2/claim-cas/idempotent/presets 42 过 /
4 红为 tools venv 缺 fastmcp 既有环境（stash 基线同红已核）
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删）；CI 终态、全量 conftest、常驻旧
树、真外部 MCP server/账号、Windows 真机未验。
