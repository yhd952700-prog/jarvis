# MCP-CHECK-D 20261227 接口核查续批 d（影子/隐形/一致性残留）

判定仍归唯一权威 `src/common/mcp_value.py`（分类规范化
`mcp_classify_text`/`mcp_canonical_key`，secret 形委托
`session_value.secret_shaped_text`）；首批形状、sweep2
visible/enabled/classify、sweep3 store 锁/bridge 串行/timeout、
b approval_flow、c exact/secret/无界已判定面未重做。探针只
临时目录先实证全中。

真缺陷与修复：
1. **影子键判读**：`destructiveHint`+ZWSP 照被忽略、
   `readOnlyHint`+ZWSP、camel/snake 冲突对（True/False）读
   read、影子 `inputSchema`/`properties` 键里的 path 参数
   不查、 benign `inputSchema` 遮住带 path 的 `input_schema`。
   现规范键同判：破坏影子键恒 write，read 只认精确键且全部
   拼写一致 True，每份 schema 拼写都查定位参数。
2. **影子拼写分类绕过**：全角/西里尔同形/组合标记/ZWSP 的
   `path` 参数、`any file`（NBSP/ZWSP）、全角/组合标记
   `delete`、`purge` 影子词元此前全判 read 直接放行。现
   分类文本 NFKD+同形折叠+去组合/隐形+Zs 折叠后判定
   （只判不改存量文本），合法 café/中文读工具仍 read。
3. **拆分 secret/非字符骑行**：空格/组合标记拆分 secret 进
   argv/reason/result、非字符（U+FDD0、U+FFFE）进
   arg/env 值/description 此前照骑。现 compact 拼写同判
   secret，非字符拒绝/读空。
4. **arguments 一致性**：NFD/NFC、NBSP/空格规范化重复键
   双存影子参数、非字符键照存、-0.0 非规范。现规范重复
   键拒绝，非字符键拒绝，拷贝 -0.0 归一 0.0。

验证：守卫 `tests/test_mcp_check_d_guards.py` 先红 4 后绿 4；
窄回归守卫 b/c/d 14 过、sweep2/claim-cas/idempotent/rpc
37 过（`--noconftest` 高载标注，终态以 CI 为准）；
`test_mcp_check_guards` 收集错为 tools venv 缺 fastmcp
既有环境（c 批已核同错）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删）；CI 终态、全量 conftest、常驻旧
树、真外部 MCP server/账号、Windows 真机未验。
