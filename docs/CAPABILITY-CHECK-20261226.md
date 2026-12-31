# 能力授予核查 2026-12-26

范围：能力授予面本体判定——能力注册表（kernels/capability
注册/查询/scope 检查/弃用退役/索引）、主权审批授予
（kernels/_sovereignty 签发/撤销/窗口/存量）、共享知识库
导出授予（gateway/export_authorization 创建/撤销/列表/
导出时检查）。已查安全未重做：host-command 能力授予
（shell-check）、permission/identity/policy/owner 既有权威、
src/identity 归档副本（非权威、零引用）。

## 真缺陷与修复

新唯一权威 `src/common/capability_value.py`（token/列表/文本
判定委托 `shell_value`）：真旗标、单行目标、枚举精确值、
动作集（裸串是一个）、有限时刻、TTL、整天数。探针先实证。

1. **已退役能力按版本仍放行**：`lookup(version=)` 返回
   deprecated/retired 条目，`check_scope` 照样 allowed。
   现只有 ACTIVE 能过 scope 检查；精确版本仍可查（检视），
   非活跃拒绝并说明状态。弃用后可退役（原 retire 只找
   active，deprecated 永远退不掉）。
2. **重注册静默升权 + 索引陈旧**：同 full_id 重注册可把
   scope L1 升 L7、换 owner，旧 owner/tag 索引仍指向新条目。
   现重注册只许改 name/description/tags/dependencies/
   metadata，scope/owner/status 变更拒绝；索引先删旧再加新，
   读面再核条目本身与索引一致。返回条目一律副本，外部
   改副本不能 widen 存储授予。注册表封顶 10000。
3. **形状垃圾半注册/拆字**：list namespace 在条目已入表后
   崩索引（半注册）、裸串 tags="abc" 拆成 a/b/c 三标签、
   scope/status 垃圾照收、query/get_all 垃圾崩。现条目
   构造即判定（token/枚举/标签集/metadata/时刻），注册
   先复判后动索引零半成品；读面垃圾读空，裸串是一个标签。
4. **弃用别名伪造**：replacement 不存在也弃用成功并铸
   `core.nope@v1.0.0` 别名。现替代须存在且 active、不得
   自指、两参数同有同无，否则整操作拒绝且状态不变。
5. **主权授予假值开闸**：`allow_wildcard="false"` 真值开
   全目标授予；裸串 actions 拆字；list principal 崩；
   ttl bool/字符串照收；reason/issued_by list 落审计；
   手工构造（从未签发）的 grant 对象能开窗口。现通配只
   认真 True，裸串是一个动作，主体/理由/签发人判定，
   TTL 有限数值，窗口以注册表存量为准（未签发/已撤销/
   篡改对象不开窗），授予注册表封顶 10000 先清死授予。
   get/revoke/list/revoke-for-principal 垃圾不崩，
   include_expired/revoked 只认真 True。
   `ActiveSovereignty` 直构垃圾 grant_id 仍留给裁定层
   纵深防御拒绝（既有契约），写面 human_sovereign 严判。
6. **导出授予 repr 身份 + 存量垃圾读全量**：list owner/
   document/note str() 化落盘，expires bool/浮点截断；
   存量 scope_type 垃圾行在 active_grants_for 读活跃，
   导出消费端 else 分支按 knowledge_all 带走全部文档；
   单篇授权空 document_id 同样活跃。现写面逐字段判定
   拒绝零写入（整天数、单行文档 id、all 范围不许带
   document_id），存量行读面清洗（scope 词表、单篇须有
   文档、身份 token、时刻可解析），垃圾行跳过不活跃；
   列表封顶 1000。

## 登记残留

- 存量坏行读面跳过不回写清洗（删数据待 Hughes 批）。
- 能力注册表/主权授予为进程内注册表既有口径，未改持久化。

## 验证

守卫 `tests/test_capability_check_20261226.py` 先红 5 后绿 5；
既有 capability 弃用别名测配套更新（替代须先注册，断言
精确别名）。回归见 journal（`--noconftest` 主机高载如实
标注，终态以 CI 为准）。
CI 终态、全量 conftest、常驻旧树未验。
