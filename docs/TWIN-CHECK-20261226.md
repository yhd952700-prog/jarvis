# TWIN-CHECK 2026-12-26 孪生核查登记

scenario-check 已覆盖孪生适配层行清洗/文本/封顶与网关 body 形状，
不重做。本批查残留面：TS 判定核心
（sidecar/src/decision-twin.ts）、双引擎契约
（src/dual_engine/decision_twin.py）、适配层裁定一致性、
网关孪生路由错误面。判定唯一权威仍是 TS 核心。

## 真缺陷与修复（探针先实证，守卫先红 6）
1. **TS 事实形状照信**：clean_length=-5/0.5 照样 ok、
   row_count=-3/2.5 照回、rows 垃圾串读空表（summary 编造
   total 0、delete 假未删）、space 声明 list 被忽略、
   approval_id 等未知事实照收。现整数事实判定、rows 须
   对象数组、非串 space 声明拒绝、事实白名单。
2. **原型链计数污染**：kind="constructor"/"toString" 经
   `in counts` 命中原型，counts 混入函数字符串。现只认
   三类本体。
3. **契约形状崩/repr 身份**：envelope list/int 被 str() 化
   成身份、params 串崩 ValueError、response/error 非对象
   AttributeError 崩、error name/message 容器 repr 骑行、
   sidecar outcome 形状照信。现全判定 fail-closed。
4. **裁定与行不一致照执行**：delete kept 含被删行照报已删、
   clear_key 与 kept 矛盾照删整键、deleted=False 但有匹配
   行照读未删；clear count 与行数不符照清；summary
   total=999/计数和不符/consent_required=False 照回。
   现裁定须与实际行逐项一致，不一致零写入拒绝。
5. **Enum kind 落盘+别名**：Enum 类别原样存入账本（JSON
   不可序列化、读面清洗后消失），返回行与账本同对象可
   外部改写。现类别归一为三类文字、返回副本；未知类别
   错误不再回显原始输入。
6. **网关 500 面**：GET/DELETE /twin 垃圾 space_id 未捕获
   DecisionTwinError 崩 500、query 无界。现 422 + 上限。

## 登记残留
- 存量坏行读面清洗不回写（删数据待 Hughes 批）。
- clear_entries 无 HTTP 路由（能力面登记，不冒充已接）。
- 孪生同意门不变；只记 Hughes 允许记的。

## 未验
CI 终态、全量 conftest（高载 --noconftest 如实标注）、
常驻旧树未含修复、真账号/Windows。
