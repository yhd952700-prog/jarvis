# TWIN-CHECK-B 20261227 孪生核查续批

范围：孪生残留面 scenario_value 形状判定、decision_twin 账本
适配、网关删除回吐；twin-check 20261226（TS 事实/契约/裁定
一致性）、decision-check（双引擎适配/裁定回填）、scenario-check
已判定面未重做，探针只临时目录先实证。

真缺陷与修复（判定唯一权威 `src/common/scenario_value.py`）：
1. evil str/dict/list 子类钩子崩且 secret 外抛（id/space/row/
   kind/rows/kept_indices），kind 子类原样存入。现 exact 类型
   判定，钩子不跑，垃圾 fail-closed。
2. 条目文本 bidi/零宽/行分隔符照存（显示欺骗）、surrogate
   照存（下游编码崩）、十万字文本/身份无界扫描、二十万坏行
   无界迭代。现 Cf（ZWJ/ZWNJ 除外）/Zl/Zp 清除、surrogate
   拒绝、原文/身份/扫描行数有界。
3. 账本 kernel 垃圾形状崩（entry 无 value、dict/str/int
   entry）、evil value 钩子、kernel 异常原文（含 secret）回吐。
   现中性 DecisionTwinError，账本值须 exact list，store/delete
   异常同样中性。
4. 新条目 id 与存量撞号时新行被读面去重遮蔽、假成功。现
   撞号重生成（有界 16 次，仍撞拒绝不记录）。
5. 网关删除回吐原始 entry_id（未清洗/可带控制符）。现先
   twin_id 判定，垃圾 422，只回吐清洗后 id。

验证：守卫先红 5 后绿 5（`--noconftest` 高载标注，终态以
CI 为准）；窄回归见 journal。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）；扫描上限外存量行不读。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
