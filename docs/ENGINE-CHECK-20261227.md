# 引擎核查登记（2026-12-27）

范围：引擎残留面——Go 引擎客户端（`src/common/go_engine.py` +
`file_hash` 唯一出口）与可选引擎 `EngineUnavailableError`
（`src/common/engines.py`）；dual-engine-check 已覆盖 TS sidecar
protocol/client 未重做，TS 判定核心不动。探针先实证（假进程）。

真缺陷与修复（新唯一权威 `src/common/engine_value.py`，
go_engine/engines/file_hash 委托）：

1. 响应形状崩：非 dict 响应 AttributeError、垃圾行
   JSONDecodeError，都不是 fail-closed。现解析判定，
   垃圾读 GoEngineUnavailable。
2. 响应 id 从不核：错 id/缺 id 的结果照收，旧响应/串话
   冒充当前答案。现真 int id 必须与请求一致。
3. 错误容器 repr 回吐（含 secret 字段）。现错误只回有界
   文本，容器读中性拒绝文案。
4. hello 假通：`protocol: true` 因 True==1 照过，容器
   go_version、裸串 methods 骑行进 status() 前端面。
   现 protocol 真 int、版本/方法表判定，status 同判定。
5. 请求形状照发：容器 method/params/space_id 原样上
   线（space 秘密 repr）、裸串 params 照发、NaN 参数
   照发。现上 wire 前判定，垃圾不发。
6. EngineUnavailableError 容器 detail/hint 骑行前端、
   空 detail 照收。现 detail 非空有界文本、hint 文本判定。
7. sha256 出口：容器 sha256 被 str() 化当哈希返回、
   字符串 result 裸 TypeError。现只认 64 位小写 hex，
   路径形状判定，垃圾 fail-closed。

验证：守卫先红 7 后绿 7；回归 guards + go_engine_file_hash
（4 skipped，二进制未建既有环境）+ system_health_degrade
13 passed 4 skipped（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、真 Go 二进制全流程（本机未建）、
Windows 真机。

## 续批 f（2026-12-27）

范围：引擎残留 exact/secret/无界形状——hello 额外键、响应严格
JSON、params 明文凭据/无界、evil 子类钩子、detail/error/space
secret 与 bidi、错误载体篡改、go 通信异常/有界读。探针临时
目录先实证全中。判定仍唯一权威 `src/common/engine_value.py`
（严格 JSON 委托 atomic_value、secret 形委托 redaction）。

真缺陷与修复：hello 重建只留 protocol/engine/go_version/methods
（api_key 等额外键不再骑行）；响应重复键/NaN/Infinity/超长行/
secret 形 result fail-closed、顶层只留 id/result/error；params
判定拷贝（exact 类型、节点/文本/整数封顶、敏感键与 secret 形值
拒绝、vault *_ref 引用放行、代理字符拒绝）；detail/error/space/
hint exact 文本（evil strip 钩子不跑、secret/bidi 拒绝）；
EngineUnavailableError detail/hint 篡改后读面再判定；go 派生/通信
异常中性 fail-closed、响应行有界读。

验证：守卫先红 5 后绿 7；窄回归守卫 f+首批+file_hash
13 passed 4 skipped（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。残留：存量坏行不回写不删。未验：CI 终态、全量
conftest、常驻旧树、真 Go 二进制、Windows 真机、真账号。

## 续批 g（2026-12-28）

范围：引擎残留新形状；首批/f 已判定面未重做，探针只临时目录
先实证全中。判定仍唯一权威 `src/common/engine_value.py`（实体
委托 grant、填充委托 path、解码委托 protocol、同义词敏感键
委托 event，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：实体/注入/边缘/filler Space 第二身份照骑，现拒绝
（café-space/system 保留）；方法边缘点段照骑，现段判定；params
同义词敏感键 jwt/dsn/database_url/token/authorization 等照骑
明文，现拒绝（token_count/country_code 保留）；编码/Unicode
连字符 secret 照骑 params/detail/error/result，现解码同判；
filler 文本/键、影子重复键（Name/name、%61/a、全角）照骑，
现拒绝；超 JS 安全整数照骑，现封顶；methods 垃圾前缀藏真
方法，现宽扫收集至帽；result+error 双载响应照收且 error 原始
容器骑出，现拒绝；vault *_ref filler/实体引用拒绝。

验证：守卫 `tests/test_engine_check_g_20261228.py` 先红 7 后绿
7；窄回归 g+首批+f+file_hash 21 passed 4 skipped
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。残留：存量坏行不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮）。部署注意：实体/注入 Space、边缘方法、
同义词敏感 params 键、编码 secret、影子重复键、超安全整数
今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、真 Go
二进制、Windows 真机、真账号。
