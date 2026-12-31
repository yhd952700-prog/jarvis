# BOOL-CHECK-D 20261227

范围：布尔残留影子/拆分/数字/无界/日志回显形状；bool a-c、flag a-c、bool-sweep 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/bool_value.py`（词表/verdict 在 TS core），同形折叠委托 `principal_names.shadow_fold_text` 唯一影子权威（bool 自有同形表删除）。

## 真缺陷与修复
1. 大写同形字：`FАLSE`（大写西里尔 А）、`nΟ` 此前 casefold 在映射后、读垃圾落默认开。现影子折叠同判；亚美尼亚 օ、无点 ı 补入唯一同形表。
2. 隐形填充：braille blank、Hangul filler、object replacement、halfwidth filler 后缀读垃圾。现影子折叠丢弃填充字（principal 判定面同受益）。
3. 拆分/leet 拼写：`f alse`、NBSP、`f.a.l.s.e`、`f-a-l-s-e`、`fals3`、`0ff`、`disab1ed` 读垃圾落默认开。现分隔符压紧+leet 数字折叠（仅含字母词，`-1` 不伪造 1，`!false`/`not false` 仍无效）。
4. 数字拼写：`0.0`/`00`/`-0`/`0e3`/阿拉伯数字 ٠ 与 `1.0`/`+1`/`01` 此前读垃圾（数值 0.0 却读 False 不一致）。现数字拼写规范 0/1，非 0/1 仍无效。
5. 无界填充扫描：兆字节空格填充整段扫描。现总长封 1MiB，70000 填充合法拼写仍读真值。
6. 日志回显原始 env 值：env_int 警告与 env_positive_float 两处把原始值写进日志（secret 形垃圾骑行）。现只记变量名与默认值；scheduler_host 自定义文案同步。

## 验证
守卫 `tests/test_bool_check_d_20261227.py` 先红 6 后绿 6；窄回归 bool 全批 21 passed、flag b/c+principal h 14 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
