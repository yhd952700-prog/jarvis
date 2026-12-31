# KERNEL-CHECK 20261226 内核核查残留面

判定归新唯一权威 `src/common/kernel_value.py`。policy/audit/
identity 等内核已覆盖面不重做，本批查生命周期门禁
（`src/kernels/_base.py`）、注册表 lookup/snapshot/drive/gap
（`src/kernels/_registry.py`）、网关内核驱动
（`src/gateway/kernels.py`）残留形状。探针先实证。

真缺陷与修复：
1. **字符串 paused/stopped 照开门**：lifecycle 变异成
   `"paused"`/`"stopped"` 时 `is_servable` 读 True，security/
   policy/event/network 门禁 fail-open。现字符串归一同枚举关门，
   ready/uninitialized/initializing 照开，缺失/None 保持既有
   UNINITIALIZED 放行语义，垃圾 lifecycle（容器/数字/未知词/
   属性爆炸）关门不崩。
2. **pause/resume 字符串状态误拒/垃圾崩面**：现按判定状态探针
   喂 TS 核心（合法集/is_paused），`"ready"` 可 pause、
   `"paused"` 可 resume，垃圾拒绝且错误文案不骑行 repr。
3. **get_entry 容器名崩**：`get_entry(["security"])` unhashable
   崩。现容器/垃圾名读 missing，精确名不变（dual lookup 旧
   「崩传播」断言同轮改 fail-closed）。
4. **KernelEntry 直构垃圾照存**：容器名/非类 target/垃圾
   var_name/accessor/reason 全存，snapshot 才崩。现直构同判定
   ValueError。
5. **注册表垃圾行崩全表**：KERNEL_ENTRIES 混入 junk 行或
   accessor 爆炸、lifecycle 属性爆炸，snapshot/gap/drive 全崩。
   现垃圾行跳过、accessor 爆炸 snapshot 如实 reason/drive 进
   errors 桶/gap 跳过、lifecycle 爆炸读 None，正常行不变
   （snapshot 垃圾 lifecycle 文本既有口径保留）。
6. **网关驱动崩面**：accessor 爆炸 500、动作后 lifecycle
   垃圾 `.value` 崩。现 accessor 读 409、current/lifecycle
   判定文本或 None、异常文案有界单行。

验证：守卫先红 8 后绿 8（见 journal）；回归见 journal。
残留：存量坏行不回写（删数据待 Hughes 批）；ERROR 状态既有
放行语义未改。未验：CI 终态、全量 conftest、常驻旧树。

## 续批 20261227 内核残留面（risk/enforcement/decorator）

判定扩唯一权威 `src/common/kernel_value.py`
（action_name/risk_tier/judged_risk_row/spec_tokens/exact_bool）；
kernel 首批 lifecycle/registry、lifecycle a/b/c 已判定面未重做，
探针只临时目录实证。

真缺陷与修复：
1. risk 查询容器/evil 子类 unhashable 崩；篡改行 tier 字符串
   崩且 tier 展开静默丢弃（enforcement 悄悄解除）、dict 行崩。
   现 exact 判定，字符串 tier 归一同枚举，已知动作垃圾行读
   CRITICAL/authority/destructive fail-closed，未知动作读 LOW。
2. parse_spec evil str 子类钩子崩 secret 外抛、未知 token 原样
   回吐、五万 token 无界解析。现有界 exact 字符串、token 封顶、
   未知 token 不回吐（已判定分类名豁免/低 tier 错误仍具名）。
3. kernel_action 容器/evil action 装饰期崩；enforce/audit/
   policy="false" 真值照武装/照跑、risk_level 容器/垃圾照骑行
   进 policy。现装饰期判定：action exact 名、五开关 exact bool、
   risk_level 只认 tier，垃圾 ValueError。

验证：守卫先红 4 后绿 4；窄回归守卫+首批+enforcement
policy/c2+risk+crosscutting 77 passed（--noconftest 高载标注，
AUDIT_DB_PATH 临时隔离，终态以 CI 为准）。
残留：存量坏行不回写不删。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。

## 续批 c（2026-12-28）身份/回显残留

探针临时目录实证，判定仍归唯一权威 `src/common/kernel_value.py`，
保留身份委托 principal_names、Windows 茎委托 path_value、secret
形状委托 session_value，不另立副本。24 家嘲讽常开，本批还账点：
内核名还能有第二拼写、secret 还能从错误文本回显。

1. 内核名命名空间/保留/Windows 别名/尾点/ADS/路径/编码/全角/
   大小写/隐形/bidi/私用未分配/secret 与分隔拆分 secret 照骑，
   与裸名并存第二身份；evil str 子类钩子照跑。现 exact 判定
   拒绝，café/中文保留。
2. 动作名全角/同形拼写照判武装、risk lookup 却查不到静默
   解除。现只认小写 ASCII canonical 名，保留/Windows 段拒绝；
   51 个已登记动作全过。
3. 全角 lifecycle 读垃圾而非同一门（risk tier 早已折叠）。
   现 NFKC 折叠同判，隐形/同形仍垃圾 fail-closed。
4. safe_text/entry reason/risk rationale secret 与分隔拆分
   secret 原样回显、reason 无界、evil 子类照骑。现 secret
   读 invalid/拒绝，reason exact 有界 4096，中文保留。

验证：守卫 `tests/test_kernel_check_c_20261228.py` 先红 5 后绿 5；
窄回归见 journal（--noconftest 高载标注，终态以 CI 为准）。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：命名空间/别名/影子内核名与动作名今后拒绝，存量此类
行读面跳过。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。

## 续批 d（2026-12-28）边缘身份/重复行/回显残留

探针临时目录实证，判定仍归唯一权威 `src/common/kernel_value.py`，
身份形状/边缘委托 principal_names，不另立副本。24 家嘲讽常开，
本批还账点：内核名边缘第二身份、重复行覆盖真行、字符串
uninitialized 在 gap 里隐形、错误文本回吐 secret。

1. 内核名边缘标点/注入字符（`.audit`/`(audit)`/`audit;rm`/
   `audit x`）照骑第二身份；动作名边缘/空段
   （`.capability.retire`/`capability..retire`/
   `capability.-retire`）照判。现委托 principal 形状/边缘
   判定，内核名字符集只认字母数字与内部 `-`/`_`，动作每段
   首尾字母数字；51 已登记动作与 14 内核名全过，café/中文保留。
2. 注册表重复行覆盖真行：伪造第二条 `audit` 行 snapshot
   覆盖真实行，垃圾容器/无界行表照扫。现 `judged_entries`
   有界扫描（4096 行收集判定行至 256），首行胜、后重复忽略，
   非 list/tuple 读空；snapshot/drive/gap 同判。
3. gap 隐形：字符串/全角 `uninitialized` 不进
   uninitialized_but_present，指示灯撒谎。现按判定状态同判。
4. 错误回显：pause/resume 错误原样回吐变异 lifecycle
   （secret/十万字），assert_servable 回吐 secret 形类名，
   safe_text 空白前缀把 secret 拉进 cap 窗口照回显。现错误
   只回判定状态（枚举/None 历史文案保留），类名判定，
   safe_text 先 strip 后判 secret、巨文本读 invalid。
5. entry target secret/evil metaclass 类名与 var_name
   dunder/关键字/巨名照存。现直构判定拒绝；spec_echo 影子
   重复 token 只回显一次。

验证：守卫 `tests/test_kernel_check_d_20261228.py` 先红 8 后绿 8；
窄回归 kernel 四批+enforcement+dual transition/snapshot/
registry/drive 52 passed（--noconftest 高载标注，终态以 CI 为准）。
残留：存量坏行读面跳过不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：边缘/注入内核名与动作名今后拒绝，
重复注册行后行忽略。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。

## 续批 e（2026-12-28）
范围：内核残留新形状；首批/20261227/c/d 已判定面未重做，探针
临时目录实证全中。判定归唯一权威 `src/common/kernel_value.py`
（解码委托 protocol、填充字形委托 path，不另立副本）。
1. 编码/Unicode 连字符 secret（`%73k-…`/`sk&#45;…`/`sk‐…`/
   `\u0073k-…`）照骑 safe_text/enforcement 回显与 reason/
   risk rationale。现解码+连字符折叠同判拒绝；fish & chips/
   100% coverage/café 保留。
2. 填充字形（Hangul/Braille blank/对象替换）全隐形文本照骑
   回显/reason/var_name/target 类名。现委托 path filler 判定
   拒绝。
3. 垃圾前缀藏真行：judged_entries 只扫原始前 4096 行、
   judged_enforced_actions 只扫前 256 行，垃圾行藏掉真内核/
   真动作。现有界宽扫 10000 收集判定项至帽 256。
验证：守卫 `tests/test_kernel_check_e_20261228.py` 先红 5 后绿
5；窄回归 kernel 五批 30 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除。
残留：存量坏行读面跳过不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：编码 secret、填充字形文本今后
拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。

## 续批 f（2026-12-28）
范围：内核残留新形状；首批/20261227/c/d/e 已判定面未重做，探针
临时目录实证全中。判定归唯一权威 `src/common/kernel_value.py`
（影子词委托 retention、空格 token 身份委托 mascot，不另立副本）。
1. 包裹/leet/点斜杠词表（`【paused】`/`pau5ed`/`【HIGH】`/
   `H1GH`/`【full】`/`fu11`）读垃圾/None，影子 paused 丢状态、
   影子 HIGH 静默解除 enforcement。现读真词；空格文本、编码残留、
   零宽、同形字仍垃圾。
2. 空格 token 第二身份（`teacher account:alice`/`team nu11`/
   `lead alice•bob`）照骑 safe_text/reason/enforcement 回显。
   现委托 mascot 判定拒绝；Alice Smith/read:docs guide/café ★/
   modern • calm 散文保留。
3. 影子词表动作（`h.igh`/`c.ritical`/`p.aused`）与 leet 保留段
   （`nu11.retire`）计入已武装动作，spec 回显 `h.igh` 读动作而非
   层级。现动作拒绝、spec 影子层级回显真层级并去重。
4. 配套：已注册动作 `policy.register_rule`/
   `policy.unregister_rule` 被宽泛 labelled-text secret 判定拒绝
   致内核导入崩溃（基线收集红）。现动作标识符只在含 secret/
   labelled 片段时判 secret，sk- 形仍拒绝。
验证：守卫 `tests/test_kernel_check_f_20261228.py` 先红 4 后绿
4；窄回归 kernel 六批 29 passed / 5 红（dual_engine
global_legacy space 判定基线红，非本批 diff；--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除。
残留：存量坏行读面跳过不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：影子词表今后读真词，空格 token 身份
今后拒绝，影子动作今后不计武装。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
