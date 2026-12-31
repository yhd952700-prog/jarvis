# IDENTITY-CHECK 2026-12-26 身份核查

范围：identity 本体判定面——permissions/scope/metadata/
display_name 写面、seed/backup 存量坏行、grant/revoke/check、
网关只读视图。principal 命名归 principal-check 权威
（principal_names），human/decider/approvers 归 owner-check，
协作/Space 角色归 role-sweep，账号类型归 account-check，
API key 归 key-check，不重做。已查安全未重做：命名空间不相交
+ claim_slot 单写者、human 正向白名单、注册表完整性
fail-closed、账号树防提权 grant_decision、suspend 召回授权。

## 真缺陷与修复（新唯一权威 src/common/identity_value.py）

1. **permissions 裸字符串子串授权**：`create_identity(
   permissions="readwrite")` 原样落盘，check 按子串答
   （"rea" 持有）、grant 在 str.add 崩、网关 sorted 出单字
   权限；seed/backup/账号 `set("readwrite")` 变单字权限集。
   现写面 permissions_or_none 严格判定（裸串/bytes/dict/
   非字符串条目/超界整单拒绝），存量读面 permissions_or_empty
   只留合法条目、绝不 str() 化、绝不拆字。grant_account/
   resolve_role 同走权威（此前 str() 化 + 裸串拆字）。
2. **scope 垃圾落盘崩读面**：create scope="garbage"/3 落盘，
   后续 grant/check/list/audit scope_order KeyError、网关
   scope.value 崩；seed 存量坏 scope 默认 L0（最宽）。
   现 scope_name_or_none 唯一判定，写面拒绝、读面 fail-closed
   （False/[]），seed/refresh 坏 scope 降 L7 最小权限
   （human 行仍接纳，scope 非主权门），缺失仍 L0 旧口径。
3. **metadata 非 dict 崩 namespace**：metadata="human" 落盘后
   每次 namespace/fingerprint/网关读崩。现 metadata_or_none
   判定（键有界单行），namespace/fingerprint 存量坏行不崩。
4. **display_name 无判定**：换行/超长/list 落盘进 metadata
   并对外展示。现 display_name_or_none（单行 ≤64，同 profile
   name 界），create_human/create_member/seed/refresh 同口径。
5. **存量行 str() 化铸身份**：seed principal 123/True/list/
   role: 经 str() 种子人类；backup principal/metadata/
   permissions/trust 同类（float 垃圾崩、dict 垃圾崩）。
   现 principal_or_none + permissions_or_empty +
   metadata_or_none + clamped trust，坏行跳过不拖垮整批。
6. **_decode_permissions 崩/造权限**：int/dict/bool 单元格
   .strip 崩整轮加载，list 条目 str() 化成 repr 权限。
   现合法条目 only，坏形状读空；逗号手编口径保留。
7. **账号记录假值旗标/坏状态**：allow_superior_key_use=
   "false" 经 bool() 读开（canonical/normalize/from_record
   三面），status 垃圾原样落盘、自助注册 initial_status
   垃圾落盘。现只认真 True/整数 1，坏状态读 suspended，
   自助垃圾状态落 pending_approval 不冒充 active。
   AccountNode.from_record principal/parent/root 走
   principal_or_none（123 不再变根账号 "123"）。
8. **grant/revoke/check/list/audit 判定**：list permission
   崩/子串、空/换行权限可授、垃圾 scope KeyError、audit
   since 类型混比崩、get_identity list id 崩。现同走权威
   fail-closed。create_identity_with_permissions 创建失败
   不再 .id 崩、裸串不再逐字授。
9. **网关身份视图存量坏行**：sorted 混合权限崩、status/
   scope .value 崩、created_at 非 datetime 崩。现读面
   fail-closed 展示（权限合法条目、坏标签原样、时间读空）。

## 验证

新测 tests/test_identity_check_20261226.py 先红（权威缺失）
后绿 9；回归见 journal（--noconftest 主机高载，终态 CI）。

## 登记残留

- canonical tag 的 permissions/allow_superior/status 口径
  收紧后，存量含垃圾条目/字符串权限/坏状态的行 tag 不再
  匹配、fail-closed 拒收（须主人重新登记），合法行不变。
- metadata 值本身不判定（调用方 JSON 事实）；kind 标记仍
  由调用方 metadata 决定，内部调用面口径未动。
- _normalize_account_record principal 仍 str() 收敛（运行时
  节点已判定，存量行 principal 判定在 seed/from_record 面）；
  存量坏 principal 行不回写清洗，清理待 Hughes 数据批。
- src/identity/__init__.py 为已登记非权威档案（零导入），未动。

## 续批 b（identity-check-b，同日）残留面：解析/映射

前轮本体字段未重做。本批查 agent_identity 解析与
identity_mapping 三套对照，探针先实证。

真缺陷与修复（判定归 identity_value 唯一权威新增
identity_text_or_empty / identity_rows_or_empty /
principals_or_empty）：
1. **容器/bool/int str() 化铸身份**：ref 123/True/["x"] 与
   bot id 123/True/["x"]、name 123、owner ["o"] 全 str() 化
   后按 repr 匹配真人（"['x']"/"True"/"123"）。现非字符串
   读空不匹配，候选字段逐个判定取首个合法文本。
2. **同 id 重复行误判重名歧义**：同 id 同名两行 candidates
   重复计。现按 id 去重，一人一候选。
3. **空名误配**：空名旧记录与空名 Bot 按名字 matched。
   现空名永不按名字匹配。
4. **重复 canonical id 静默覆盖**：by_bot_id 后行盖前行、
   无冲突标记。现 duplicate_workbench_id 冲突标两行。
5. **active 垃圾骑行**：team active="false" 原样输出。
   现只认真 bool，其余 None。
6. **principals 裸串逐字拆**："alice" 拆 a/l/i/c/e 五个
   主体查库；容器主体 str() 化。现 principals_or_empty
   只认合法文本去重，裸串读空。
7. **prune 参数垃圾崩**：retention/max_count 字符串崩、
   now NaN、dry_run="false" 读真、source_paths 裸串逐字。
   现垃圾回 Hughes 定版默认 90 天/5 份、dry_run 只认真
   True、裸串不拆。employees 文档非 dict 形状读空不崩。

验证：守卫 tests/test_identity_check_b_20261226.py 先红
5 后绿 5；回归 identity 本体/unify/retention 共 40
passed、mapping supplement -k identity 4 passed
（--noconftest 高载，终态 CI）；ruff F,E9 净。
残留：存量坏行不回写待 Hughes 批；CI/全量 conftest/
常驻旧树未验。

## 续批 c（identity-check-c，2026-12-27）残留面：账号行规范化/tag

前轮本体/解析映射、invite-check-b 的 AccountNode 判定未重做。
本批查 `_persistence._normalize_account_record` 与
`_canonical_account`（登记残留：principal 仍 str() 收敛），
探针先实证。

真缺陷与修复（判定委托既有权威：principal_or_none /
invite_value 计数与 hash / identity_value 新增
account_row_text_or_default，_accounts 同步委托删副本）：
1. **str() 化铸身份**：principal 123/True/["x"]/{api_key:secret}
   变 "123"/"True"/"['x']"/secret repr 身份，parent/root 同类，
   换行/十万字/role: 照收。现 principal_or_none 判定，垃圾读
   "" 调用方拒收，human: 折叠，root 垃圾回 principal。
2. **计数崩/骑行**：depth/security_epoch/attempts int(inf)
   OverflowError 崩加载、bool 读 1、1e308 天文数、"5" 文本
   照收。现 account_count_or_zero 有界（depth 64/epoch
   2^53-1），attempts 垃圾读耗尽 5。
3. **hash/文本 repr 骑行**：activation/recovery hash 容器
   secret repr 落盘进 tag，source/key_auth_source/created_at
   同类，expires 容器照收。现只认真 sha256 摘要、ISO 到期、
   64 字单行文本，垃圾读空/默认。
4. **canonical tag 同面**：容器 principal 进 tag payload、
   int(inf) 崩 tag 计算。现与 normalize 同判定，合法行
   序列化不变；存量垃圾行 tag 不再匹配 fail-closed 拒收
   （须主人重新登记，同前轮残留口径）。

验证：守卫 tests/test_identity_check_c_20261227.py 先红 5
后绿 5；回归 identity 三批+invite 两批+account 两批 42
passed（--noconftest 高载标注，终态 CI）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）；CI/全量 conftest/常驻旧树/Windows/真账号未验。

## 续批 d（identity-check-d，2026-12-27）残留面：启动回填编排 + identity20 姿态/会话/硬件

前轮本体/解析映射/账号行未重做。本批查
`workbench/identity_startup`（gateway lifespan 真接）与
`security/identity20`（security_cluster 真接），探针只临时目录
先实证。判定扩唯一权威 `identity_value`
（plain_identity_mapping/identity_epoch_or_none/
identity_timeout_or_default/backfill_step_changed/
fingerprint_or_none/issuer_or_none，行/权限集合改 exact 容器
unbound 访问，profile judge_single_line exact 拷贝钩子不跑）。

真缺陷与修复：
1. **回填计数垃圾崩启动**：step `updated="x"` 时
   `int()` 在步外崩整个 run；bots 裸串逐字拆、employees
   dict 拆键成假身份；step 异常原文（含 secret）进结果。
   现计数判定垃圾读 0、行判定、错误只留类型名。
2. **retention env/源/dry_run**：days=inf、count=999999999
   照收永不清理；source_paths 裸串逐字拆；垃圾 dry_run
   读真删。现有限有界（垃圾回出厂 90/5）、裸串是一个源、
   只有 exact False 才真删。
3. **零信任 NaN/容器放行**：token_age=NaN 比较恒假读新鲜、
   容器 space 两边相等放行、max_age 垃圾照用。现 exact
   有限年龄、space 文本判定、limit 垃圾拒绝。
4. **硬件密钥**：容器 id unhashable 崩、label/fingerprint
   str() 化 secret repr 落台账、重复 register 静默覆盖并
   复活已撤销密钥、restore str() 化容器行。现全判定、
   重复拒绝、restore 坏行跳过、台账封顶。
5. **SSO issuer**：userinfo/换行/超长 issuer 照启用、
   容器 client_id 照收。现 https+host+无 userinfo/碎片
   有界判定。
6. **会话**：inf/NaN 超时与 NaN 时钟永不过期、容器
   subject/space 照存、validate 过去时刻把 last_seen
   倒拨、restore inf/bool 时间戳与容器主体照收。现超时
   判定回默认、时钟 exact epoch、倒拨拒绝、restore 只认
   sha256 键+判定行、台账封顶。
7. **异常登录/姿态面**：bool ts 计失败爆发、容器 device
   骑行、evil dict 子类钩子崩且 secret 外抛（biometric/
   zero/mfa/session-policy）。现 epoch/文本判定、exact
   dict 判定 fail-closed；MFA sms 只认真 True。

验证：守卫 tests/test_identity_check_d_20261227.py 先红 8
后绿 8；窄回归 identity 四批+candidate20+principal-e
53 passed（--noconftest 高载标注，终态 CI）；retention/
converge startup/profile 红为稀疏树缺 sidecar/conftest
既有环境（stash 对照同红）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）；CI/全量 conftest/常驻旧树/Windows/真账号未验。
