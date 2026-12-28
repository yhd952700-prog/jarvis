# SERIES-CHECK 20261227

范围：序列残留面——描述统计 series 适配/信封/verdict 回填（`src/common/descriptive_stats.py`、`src/dual_engine/descriptive_stats.py`）；forecast/radar/signal/aggregation 已判定面未重做，探针只临时目录先实证全中。判定唯一权威 `src/common/series_value.py`，信封委托 failure_value，TS 核心仍是统计权威。

真缺陷与修复：
1. **evil 子类 secret 骑行 + 巨 int 裸崩**：evil int repr（含 secret）进 IPC 事实，`10**100000` str() 转换限裸崩。现 exact 类型事实，超 float 范围读 overflow，TS 以溢出文案拒绝。
2. **序列走无界 + evil 迭代原样抛**：无限生成器挂死、evil 迭代器 secret 原文上抛。现有界走封顶 1,000,000，垃圾中性 DescriptiveStatsError 零回吐。
3. **信封垃圾**：容器 space 字符串化（含 secret）、不可哈希 method 裸崩、secret params 骑行、非 mapping response/error 裸崩、容器 error repr 骑行。现全判定，垃圾 fail-closed。
4. **transport/sidecar 原文回吐 + 垃圾信封触 sidecar**：现只留异常类型名，垃圾信封判定后拒绝、零触碰，outcome 形状判定。
5. **verdict 回填未判定**：NaN mean、负 std、bool/999 count、-1/999/bool/重复 outlier 下标照收。现只认 TS 发射形状并与 staged 样本数对账（count/空单点一致性、min≤median/mean≤max、sum≈mean×count、下标严格递增界内），垃圾中性拒绝。

验证见 journal。存量坏行不删；CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。

## 续批 b（20261227）

范围：序列残留 exact/secret/无界形状；首批已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/series_value.py`。

真缺陷与修复：
1. **evil Mapping 信封造假**：evil Mapping/dict `get()` 钩子伪造 ok/result、outcome、request 照过。现信封/请求/outcome 只认 exact dict 发射形状，钩子永不跑；transport 异常类型名判定。
2. **secret/bidi 骑行**：secret 形 space、良性键下 secret params 值、error name/message/reason secret+bidi 原文、sidecar 拒绝 message secret、secret 形类名进 IPC 事实/values_type 全照骑。现权威处拒绝/中性化，类型名只认有界标识符。
3. **params 静默截断**：values 事实表 2000 条被清洗截到 1000，大序列必被 verdict 对账拒。现 values 逐事实判定封顶 1,000,000 整表保留，通用超限容器拒绝不截断。
4. **verdict 编造**：std 999（range 2）、min==max 而 std 5、count-2 median≠mean 照收。现 sample std 受 range 上界（Popoviciu ddof=1）、count-2 中位/std 精确、中心容差收紧。
5. **evil 容器迭代钩子**：list 子类 `__iter__` 产出不同样本。现 list/tuple/set/frozenset 子类只读存储内容。

验证见 journal。存量坏行不删；CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。

## 续批 c（20261227）

范围：序列残留 exact/secret/无界/影子/一致性形状；首批+b 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/series_value.py`。

真缺陷与修复：
1. **隐形插入 secret 骑行**：变体选择符/非字符/CGJ/NBSP 插入的 secret 绕 exact 脱敏进 params/error/space，NFD/NFC space 双影子。现隐形类全拒 + 去 Zs compact 后 secret 判定，space NFC 单一身份、纯标记名读缺席。
2. **evil 键钩子**：fact/summary/envelope/error 的 evil str 子类键在 set/lookup 跑 hash/eq 钩子。现 exact str 键先判，钩子永不跑。
3. **fact 不对账**：number 无 v、bigint `--123`/unicode 数字/`0001`/小文本、repr 与 v 不一致、number 带 type 照过。现只认生产者逐 kind 发射形状并对账，-0.0 归一。
4. **verdict 编造 + 垃圾 expected**：std 0/极小配宽 span、mean 需样本超 max 照收，垃圾 expected_count 静默忽略未对账，indices 巨下标照收。现 std 下界（两极值样本）+ mean 极值界，垃圾 expected 拒绝，下标封样本上限。
5. **信封别名回填**：判定后改调用方 result 即改已接受信封，secret result 照骑。现有界 plain 拷贝 + secret/invisible 字符串拒绝。
6. **params 扫描无界**：5M 字符串整段 secret 扫描约 26s、nonfinite/巨 int 骑行、栈无界。现长度/节点/字符预算先判，nonfinite/巨 int 拒绝。

验证见 journal。存量坏行不删；CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
