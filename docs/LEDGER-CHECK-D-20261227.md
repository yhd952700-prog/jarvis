# 台账核查续批 d 2026-12-27

范围：台账残留面——ops 用量台账 drilldown 适配器
（`src/ai/ops_console.py` `drilldown`）行/身份/字段/
筛选形状与 TS verdict 回填。财务/记账/升级/selfmod/
用量/经济台账已判定面未重做，探针只临时目录先实证
全中。TS 核心仍是保留行判定唯一权威；Python 侧形状
判定扩唯一权威 `src/common/ledger_value.py`。

## 真缺陷与修复

1. **verdict 回填未判定**：index=-1 回绕选错行、
   999 崩、重复/乱序 index、count=999、total 不对账
   （-5 对 999）、非 dict verdict/裸串 items 崩、容器
   error unhashable 崩、secret error 串回吐、额外
   secret 键骑行。现 exact TS 形状判定：error 只认
   已知四名，items 严格递增在界、count/total 与
   items 精确对账，垃圾中性 ValueError fail-closed。
2. **垃圾 rows 逐字迭代**：裸串/dict 按字符/键迭代、
   int 崩、行数无界。现只认 exact list/tuple 封顶
   100000，垃圾零 IPC 拒收。
3. **容器身份冒充**：actor=`["Mia"]` 以 repr 匹配
   bot=`"['Mia']"`。现身份只认 exact 有界文本，
   垃圾得唯一负码不匹配任何筛选/其他垃圾字段；
   缺失/假值标量仍是空身份旧口径。
4. **secret 骑行输出**：容器 actor/cost 原样进结果、
   容器筛选原样回吐 filters。现字段/筛选清洗，
   垃圾读 None。
5. **evil hook 执行**：筛选/行值 `__bool__`/`__int__`
   被调用。现 exact 类型判定，hook 永不运行，垃圾
   token 读 TypeError 事实。
6. **天文整数跨 IPC**：十万位 token int 整串送核心。
   现 64 位十进制封顶，超界读 OverflowError 事实。

合法行/筛选/limit 与合法 verdict 口径不变（真 TS
drilldown 套通过）；非 dict 行仍按 TS 旧口径在被
判定到时 AttributeError。

## 验证

守卫 `tests/test_ledger_check_d_20261227.py` 先红 23
后绿 25 passed；窄回归守卫+ledger 首批/c+真 TS
drilldown+ops_guard+export-d **79 passed**，ledger-b+
usage-ledger **20 passed**（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号用量行。
