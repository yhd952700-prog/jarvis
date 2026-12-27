# PLUGIN-CHECK 20261226 插件判定面核查

唯一形状权威 `src/common/plugin_value.py`（label/plugin_id/
module_path/scope/capabilities 写严读宽/dict/text/true_flag）。
插件是否可激活仍归内核/网关门（admin、Space 绑定、兼容声明），
本批只修形状判定，fail-closed。sandbox-check 已覆盖技能/外部插件
沙箱形状（network/approved/enabled 真值），未重做；外部插件
manifest 校验与 approved parse_bool 已查一致未重做。

真缺陷与修复：
1. 内核注册表存量坏行崩启动：`registry_index.json` 损坏/非 dict/
   plugins 非 list、行缺字段、status 垃圾、scope L9、metadata
   list、capabilities 裸字符串、重复 id 任一即整表崩或毒化。
   现逐行判定跳坏行保好行、首 id 为准、capabilities 裸串读空
   不逐字拆、metadata/compatibility 非 dict 读空、module_path
   形状判定后才算可激活、坏时间戳读 None。
2. 内核注册写面无判定：name 空白、capabilities 裸字符串
   `"readwrite"` 落盘逐字判定、scope list 崩、metadata list
   落盘后 activatable 崩、plugin_id list 落盘。现逐项判定拒绝，
   scope 大小写规范化，capabilities 去重保序。
3. 内核 id 面 unhashable 崩：get/unregister/load/activate/
   deactivate/compatibility 传 list 崩 TypeError；compatibility
   required 裸字符串逐字拆。现坏 id 读缺失/False，裸串不拆。
4. discover 过滤垃圾崩：min_version list 在 Version() 崩
   TypeError、scope/kernel_type 垃圾。现判定后读空集；
   `_version_ge` 非字符串读 False；compatibility 内核版本声明
   非字符串标签拒绝激活。`plugins.auto_start` 配置垃圾此前
   默认开，现缺失才默认开、垃圾 fail-closed 关。
5. `src.plugins` 注册表：空名注册成 `__`、scopes 裸字符串、
   `auto_start:"false"` 原样落盘读回开；import 任意行（含
   非 dict）全收、list 随后崩。现写面判定拒绝，import 只收
   合法行并清洗（scopes 裸串读空、旗标只认真 True），存量
   坏行读面清洗不崩 list，get/check/unregister 坏 id 不崩。
6. `src.plugins` manager：state 一条坏行整批丢失、scopes 裸串、
   name list 落盘；save 时磁盘 metadata 非 dict/损坏崩；
   load_plugin 名字穿越（`../`、点路径）与 force `"false"`
   真值、get/lifecycle 坏 id 崩。现逐行跳坏行、磁盘坏形状
   不崩 save、名字单 token 判定、force 只认真 True。

验证：守卫 `tests/test_plugin_check_guards.py` 先红（权威缺失）
后绿 5 passed（`--noconftest` 主机高载如实标注，终态以 CI
为准）。

登记残留：存量坏行跳过不回写清洗（删数据待 Hughes 批）；
unregister 保留 UNLOADED 行既有口径未动；双 PluginRegistry
（内核与 src.plugins）本体仍两份（合并是替换批，未冒充清零）；
`check_compatibility` 版本解析失败假设兼容既有口径未动
（packaging 权威测钉住）。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复、真插件
激活端到端。

## 续批 b（20261227，plugin-check-b）

范围：残留面——外部插件 registry 读面/_public/manifest 写面、
register/approve/execute 形状、网关插件 _serialize、
PluginMetadata 直构。首批内核/src.plugins registry+manager、
sandbox-check、migration-check 已覆盖面未重做，探针先实证。
判定扩唯一权威 `src/common/plugin_value.py`
（label_or_empty/tools/tool_names/permissions/vault_ref）。

真缺陷与修复：
1. `_public` 坏行 KeyError 崩整表；tools/permissions 裸串逐字
   拆；name/version/status/description 容器骑行前端；
   space_id 容器 repr 化；vault_ref 额外字段（含 secret）骑行。
   现逐字段判定清洗，tools 只收真名行、permissions 只收允许
   名、vault_ref 只留 entry_id/field/inject_as，list 跳非 dict 行。
2. manifest 写面 str() 强转：name/version/description/tool
   description 容器 repr 落盘。现非文本拒绝，id/entrypoint/
   tool name 非文本读空后被既有正则拒。
3. register/approve/execute：status 容器 repr 进错误、tools
   裸串/坏行崩工具名集、install_dir/entrypoint 容器 Path 崩、
   install 重复查非 dict 行崩、tool_conflict 回吐他插件 id。
   现全判定 fail-closed、错误中性。
4. 网关 `_serialize`：capabilities 裸串逐字拆、None 崩、
   activatable/is_builtin `"false"` 读 True、error/name 容器
   骑行。现判定清洗、旗标只认真 True。
5. `PluginMetadata` 直构：name/version 容器照存、scopes/
   resource_types 裸串、auto_start/requires_internet/
   is_singleton `"false"` 照存。现 __post_init__ 判定清洗，
   默认 auto_start True 不变。

验证：守卫 `tests/test_plugin_check_b_guards.py` 先红 4 后绿 4，
与首批合跑 8 passed（临时 AUDIT_DB_PATH，`--noconftest` 高载
标注，终态以 CI 为准）；external/surface/auto-start 回归
21 passed、8 红为 Go 引擎二进制缺失既有环境（install 哈希
fail-closed，单跑同证）；ruff F,E9 净。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
如实未验：CI 终态、全量 conftest、常驻旧树、真插件激活/
执行端到端（Go 二进制缺失）。
