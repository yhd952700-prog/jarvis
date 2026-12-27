# CATALOG-CHECK-C 20261226 模型目录核查续

判定扩入既有唯一权威 `src/common/catalog_value.py`
（`capability_map_or_none/or_empty`、`context_length_or_none`、
`pricing_or_none`、`task_rules_or_none/or_empty`）；catalog-check
模型/能力/技能目录读面、catalog-check-b 模型配置写面/预设、
provider/discovery/config 已覆盖面均未重做。本批查残留：
Model Hub 目录实体（provider/account/model/binding/global）
store+service 形状。

真缺陷与修复（探针先实证）：
1. 存量假值开闸：`enabled="false"`/`credential_present="false"`
   文本存量经 bool() 读真——停用模型进目录、无凭证读有凭证。
   现读面只认真 True/1。
2. 假 verified：`set_provider_status(verified="false")` 真值
   放行 connected。现只认真 True。
3. 能力假值：`{"text_chat":"false"}` bool() 读能聊天、容器键
   str() 化。现能力图判定，假值读 False。
4. 目录字段垃圾照收/崩面：`javascript:` base_url、list
   display_name 崩 sqlite、banana status/source/mode 崩 CHECK、
   context_length `"abc"`/True、pricing `"free"`/负价、
   capabilities list、oauth_config list、task_rules 裸串逐字
   迭代、global pk list 崩。现 store 写面统一判定 ValueError
   拒绝零写入，读面垃圾读空/未定价/无能力不崩整目录；
   service create/update 同判定 ValidationError。
5. 列表过滤崩面：`list_models(capability=[...], q=[...])`
   崩；`list_bindings(agent_ids="ag1")` 裸串逐字拆。现判定
   过滤，裸串是一个员工。

验证：守卫 `tests/test_catalog_check_c_guards.py` 先红
（权威缺失）后绿 4 passed；回归 catalog 三批+model_hub_store
30 passed、model_hub_api 3 passed、B23 7 passed
（`--noconftest` 高载如实标注，终态以 CI 为准；
oauth_discovery 在 --noconftest 下收集期缺 conftest 路径，
非本批）。flake8 F,E9 净。

登记残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；
oauth_config 内容内部形状归 oauth 面。
如实未验：CI 终态、全量 conftest、常驻旧树、真厂商账号。
