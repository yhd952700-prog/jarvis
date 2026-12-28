# CHAOS-CHECK-C 20261227（混沌核查续批 c）

范围：混沌残留 exact/secret/隐形/无界/一致性形状；chaos
a/b、drill a/b/c、simulation a/b/c 已判定面未重做，探针只
临时目录先实证全中。判定仍归唯一权威
`src/common/simulation_value.py`（secret 扫描委托 redaction
`contains_secret`，secret 键委托 payload_value `secret_key`）。

真缺陷与修复：
1. **分割 secret 骑行**：变体选择符/组合标记/NBSP/空格分割
   的 secret 过 detail/evidence/error 文本（exact 扫描看不
   见拼回形，全空格 compact 又把前词粘上前缀漏检）。现去
   隐形插入后扫描 + 相邻至多四 token 拼回扫描；合法 emoji
   变体选择符文本保留。
2. **影子 secret/error 键**：`api‍key`/`api key`/带重音
   拼写绕 secret 键扫描，`error‍`/`Error` 绕 passed 场景
   error 检查，影子 failed detail 读 passed。现 compact 键
   扫描、error 影子拒绝、detail compact 对账。
3. **evil 钩子崩**：报告/场景/counts 的 evil 键与
   schema/tier/status/id/label、verdict failure/status/tier/
   counts 键、params 键的 eq/hash 钩子崩出判定。现 exact
   键集 + exact 文本判定，钩子永不运行。
4. **数字事实造形**：inf/inf 读计数 ok，unicode 数字/
   下划线/填充 num、bool num 999、10 万位 float num 照过。
   现 staged 事实只认生产者形 str(int)/repr(float)/
   "0"|"1"/""，有界 1e9，额外键拒绝。
5. **古代/非发射戳**：0001 年、空格分隔、基本格式、Z、
   +09:00 戳照作 ready 报告。现只认
   `datetime.now(timezone.utc).isoformat()` 发射形、年份
   ≥2000、UTC 偏移。
6. **历史按位置选行**：cap/dedupe 按存储位置，乱序最新
   演练掉出 cap、同 drill_id 旧副本胜新副本；满账本记录
   旧重放淘汰更新演练。现按 finished_at 选行/去重/保留
   （同刻后位胜），ops 记录走同一历史判定。

验证：守卫先红 6 后绿 6；窄回归 chaos a/b/c +
simulation 20261226/20261227/b/c + drill a/b/c +
backend-d chaos **51 passed / 10 红**为稀疏树缺
sidecar/frontend（entry not found，与本批无关）
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9
净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿
轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
