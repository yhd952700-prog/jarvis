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
