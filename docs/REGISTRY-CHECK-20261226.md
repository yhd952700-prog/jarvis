# REGISTRY-CHECK 2026-12-26（registry-check-b）

范围：注册表残留面。前 registry-check 被执行风险卡挡未做；agent-check
已覆盖 agent_registry/require_agent，kernel-check 已覆盖内核注册表
lookup/snapshot，terminal-check 已覆盖 process_registry 判定，
dedup 已处置 PluginRegistry/ToolRegistry/ModelRegistry 同名，
catalog/plugin/tool/skill/app 已覆盖面不重做。本批查
plugins/version_registry、upgrade/migration_registry 本体判定，
providers/registry 只复核。

唯一权威：`src/common/registry_value.py`（名称/id/版本/分数/时刻/
旗标判定；通用文本/旗标委托 upgrade_value，分数有限委托
money_amount，不另立副本）。

## 真缺陷与修复（探针先实证）

1. 版本条目垃圾照存/崩面：容器 name unhashable 崩、容器 sha 与
   NaN/"false" score 照存、空 name/sha 照收、inf created_at 照存。
   现 VersionEntry 直构同判定，垃圾 ValueError。
2. 语义重复绕过：`1.0` 与 `1.0.0` 字符串不同照双登记。现 packaging
   语义相等即重复拒绝。
3. 回滚被撤销：rollback 到 1.0 后登记旧版 0.9，active 跳回最高
   2.0。现只有新最高版才移 active 指针，backfill 不抢指针。
4. 读面垃圾崩：active/compare 容器 name unhashable 崩、变异行
   version 容器让 register 抛 InvalidVersion、compare 骑行垃圾。
   现读面判定、变异垃圾行跳过 fail-closed。
5. 迁移条目垃圾照收/崩：容器 id/kind/版本/摘要、"false" 旗标真值
   读、容器 forward_fix .strip 崩、版本倒退 2.0->1.0 照过。现直构
   同判定（kind 字符串值归一枚举、旗标只认真 bool、版本跨度只许
   向前），垃圾 MigrationGateError；validate 复判变异行。
6. 迁移门垃圾崩：authorize 容器 id unhashable 崩、容器
   authorization .strip 崩、pre_upgrade 未知 id 抛 KeyError。现一律
   MigrationGateError fail-closed，错误文案不骑行 repr。

## 复核无缺陷

- providers/registry：未知/容器/None/空 id 一律 UnknownProviderError
  fail-closed 不降级 mock，registry() 返回副本隔离。未改。
- process_registry：terminal_value 已判定（space/bot/session/pid/
  grace），未重做。

## 验证

守卫先红 5 后绿 6 passed（tests/test_registry_check_guards.py）；
回归 version rollback + upgrade migration 9 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

如实未验：CI 终态、全量 conftest、常驻旧树。存量坏行不回写
（删数据待 Hughes 批）。

## 续批 c（2026-12-27 registry-check）
范围：ErrorCodeRegistry/ErrorDefinition 残留面（前批 version/migration/
providers/process、flag/l10k/acp/integration/legal/compliance 已判定不重做）。
判定扩唯一权威 registry_value（error_code 单 token、http_status 真 int
100..599）。真缺陷：容器 code get/has/unregister unhashable 崩、垃圾
definition（容器 code/串 category/串 http/"false" retryable）照收或崩、
register_many 裸串逐字、部分登记、垃圾 category 静默、篡改行 to_dict/
list 崩或骑行、create_error 错误文案骑行容器 repr。现全判定 fail-closed，
register_many 原子，读面垃圾读 None/False/[]，篡改行跳过。
验证：守卫先红 4 后绿 4 passed；回归 error-codes+registry 守卫 45
passed（--noconftest 高载标注，终态 CI）；ruff F,E9 净。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。存量坏行不回写。

## 续批 e（2026-12-27 registry-check）
范围：dual_engine registry_fields 适配残留 envelope/build/unwrap/client/sidecar/judge；TS 判定核心、store 调用方、已判定注册表不重做。判定扩唯一权威 registry_value（委托 failure_value）。
真缺陷：容器/十万字 space 进 IPC、unhashable method 崩、未知 method 回吐、裸串 params 崩、secret params 照进、非映射 response/error 崩、容器 error repr 骑行、transport/sidecar 异常原文回吐、垃圾信封触达 sidecar、非映射 outcome 崩、judge 裸 dict。现全判定 fail-closed，secret 键丢弃，垃圾零触达 sidecar，真 typed 事实保活。
验证：守卫先红 4 后绿 4 passed；回归 dual registry_fields+旧 registry 守卫红为稀疏树缺 sidecar/既有环境（stash 对照同红，--noconftest 高载标注，终态 CI）；ruff F,E9 净。存量坏行不删（Hughes 已批删，备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、真 sidecar、Windows 真机。

## 续批 f（2026-12-27 registry-check）
范围：出站主机登记表残留面（security/egress_registry 条目直构/
is_loopback/lookup/missing_hosts/grouped_egress；version/migration/
error-code/registry_fields 已判定不重做）。判定扩唯一权威
registry_value（egress host/text/personal/disclosed），回环委托
唯一权威 common.loopback，不另立副本。
真缺陷：127.evil.com/127.0.0.1.evil.com 被 startswith("127.") 读成
回环，未登记出站主机绕过扫描门；missing_hosts 裸串逐字拆、容器
host repr（含 secret）骑行；lookup 容器 str() 化、尾点/端口形漏认；
EgressEntry 容器字段/egress="false"/裸串 disclosed_in/personal_data
垃圾照收；篡改行 grouped_egress 崩、容器 feature 骑行前端、
egress="false" 计入真实出站。现全判定 fail-closed：形似回环的
公网主机不读回环，垃圾读 <invalid-host> 零回吐，条目直构同判定，
分组复判定跳过篡改行、计数只数判定行。
验证：守卫先红 5 后绿 5 passed（tests/test_registry_check_f_guards.py）；
回归 egress 扫描/全登记/分组覆盖 + registry 四批守卫绿，egress 全文件
66 红为稀疏树缺 installer/ui2 披露文件既有环境（stash 对照同红，
--noconftest 高载标注，终态 CI）；ruff F,E9 净。存量坏行不删
（Hughes 已批删，备份+清单+CI 绿轮）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机。


## 续批 g（2026-12-27 registry-check）
范围：网关模型注册表残留面（model_gateway/model_registry 直构/
register 重复索引/to_dict/persist/load、dual_engine/
model_registry_judgement 适配信封/verdict 回填、
model_registry_extended 直构/register/update/query/compare/
stats；version/migration/error-code/registry_fields/egress/
integration/metrics/device/compliance 已判定不重做）。判定扩
唯一权威 registry_value（selected/capability/merge verdict 精确
形状+索引/token 对账、typed-fact params 精确判定不误删
*_token 事实键），模型字段委托 model_value、严格 JSON 委托
atomic_value，不另立副本。探针只临时目录先实证。
真缺陷：直构容器 identity/secret owner/caps 垃圾照收 repr/to_dict
骑行或崩；重复 register 旧 provider/status 索引残留、篡改
provider 注销 KeyError 且行已删；篡改/垃圾行 to_dict/list/len
崩或骑行；容器 storage_path 崩、load/merge 重复键后者胜；
双引擎适配信封容器 method unhashable 崩、secret params 照进、
非映射 response/error 崩且容器 repr 骑行、transport/sidecar
异常原文回吐、verdict selected=-1 回绕选错模型/999 崩/重复/
额外 secret 键照收；扩展表直构 tier/status/caps/cost/benchmark
垃圾照收、register 容器 id 崩、contains/filter 容器崩、query
裸串 caps/垃圾 tier/串 min_context 崩或误读、compare 裸串/
容器崩、篡改行 stats/compare/best 崩或骑行、垃圾行 query
骑行。现全判定 fail-closed：直构同 from_dict 判定、重复登记
先清旧索引、读面只回判定行、落盘路径判定+严格 JSON、信封/
params/verdict 精确判定、扩展查询垃圾过滤读空。
验证：守卫先红 5 后绿 5 passed
（tests/test_registry_check_g_guards.py）；回归 registry 五批+
model 守卫 29 passed、dual model-registry+persistence 选集
16 passed（--noconftest 高载标注，终态 CI）；model-gateway-deep/
mlops 组合 163 passed/56 红为 venv 缺 pybreaker/rouge 既有环境；
ruff F,E9 净。存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 provider/账号。
