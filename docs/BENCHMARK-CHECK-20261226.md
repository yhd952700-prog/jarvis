# BENCHMARK-CHECK 20261226

基准核查残留面（eval-check 已覆盖 sizing 计数，quality/router
已覆盖；本批不重做）：CLI benchmark adapter 数字事实/裁定解码、
run-id 列表、baseline/report 身份、篡改 run 事实、dual wrapper
信封/方法/params/响应面。探针先实证。TS 基准判定不动。

## 真缺陷与修复（新唯一权威 `src/common/benchmark_value.py`）

身份/空间/方法/params 判定委托 `quality_value`。

1. **数字事实垃圾**：bool/string 分数读成数字、容器分数裸崩、
   篡改 verdict special KeyError。现真数才收、special 白名单。
2. **run_ids 裸串放大**：`"r1"` 逐字拆成 r/1 比较；不可哈希 id
   裸崩。现只认 list/tuple 真文本 id、封顶，垃圾 ValueError。
3. **baseline/report 不可哈希崩**：现身份判定 fail-closed，
   get 垃圾 type 读 baseline None 不回吐容器。
4. **篡改 run 事实崩**：字符串 type/status `.value` AttributeError。
   现 enum 成员判定 fail-closed。
5. **wrapper 信封/方法/params**：容器 space repr 骑行成信封、
   list params 照转 dict、不可哈希 method 裸崩。现全判定拒绝。
6. **unwrap 垃圾崩/repr 骑行**：非 mapping/error 字符串崩、容器
   error name/message repr 进错误。现判定清洗不回吐。
7. **CLI 缺属性崩**：Namespace 缺 status/baseline_command 等
   AttributeError。现 getattr 默认、未知命令 rc1。

## 验证

守卫先红 7 后绿 7；dual benchmark 回归 2 passed；ruff F,E9 净
（`--noconftest` 高载标注，终态以 CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）；CI 终态/全量
conftest/常驻旧树/真账号未验（Hughes 安装后自己接通）。
