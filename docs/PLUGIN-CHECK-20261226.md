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
