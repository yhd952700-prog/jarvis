# CHAIN-CHECK 20261226

链残留面核查（audit/evidence 主面未重做，探针先实证）。

## 真缺陷与修复

新唯一权威 `src/common/chain_value.py`，通用文本/旗标判定委托
upgrade_value；`hash_chain` 与委派登记接线。

1. **算法/版本容器崩面**：`compute_hash(["sha256"], ...)`、
   `verify_declared_hash(["sha256"], ...)`、
   `verify_by_canon_version(["CURRENT"], ...)` unhashable 崩。
   现判定后 fail-closed（unknown/unknown_version/ValueError）。
2. **数据/期望形状**：数据非 bytes 崩 TypeError、期望摘要容器
   骑行。现 compute 拒绝、verify mismatch；bytearray 同摘要。
3. **记录非法 JSON 建链**：record 含 NaN/Infinity 照建链且
   verify True（非法 JSON、跨语言不一致）。现有限 JSON 判定，
   build 拒绝、verify False。
4. **mixin 垃圾崩面**：records 非 dict、chain 裸串、alg 容器、
   record 无 to_dict/to_dict 非 dict 全崩。现 verify False、
   build ValueError，正常链往返不变。
5. **委派链形状**：裸串 chain 逐字拆、容器 id/goal/task
   str() repr 落盘、`set_spawn_paused("false")` 真值读已暂停、
   finish status banana 照存。现裸串是一个 id、容器读空、
   只有真 True 暂停、未知终态读 failed。

## 验证

守卫 `tests/test_chain_check_20261226.py` 先红 6 后绿；
`--noconftest` 高载标注，终态以 CI 为准。

## 残留

存量坏链不回写（删数据待 Hughes 批）；CI 终态、全量
conftest、常驻旧树、真账号委派未验。
