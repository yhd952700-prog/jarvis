# MODEL-CHECK-E 20261227

范围：model 残留 exact/secret/无界形状；model a/b/c（registry/pick/reference）、d（discovery verdict/envelope）、discovery-d（私网拼写/编码 Key）已判定面未重做。探针只临时目录先实证全中。判定仍归唯一权威 `src/common/model_value.py`（secret 形委托 `session_value.secret_shaped_text`，形状委托 `catalog_value`，金额委托 `money_amount`）。

## 真缺陷与修复
1. registry 文本 evil/secret/无界：str 子类 `strip()` 把垃圾造 `admin` 身份，secret 形 id/label/owner/version/text 原样进注册表，Zl 行分隔骑行，兆字节填充整段扫描。现 `_label` exact str、原始长度先判、secret 与 Zl/Zp 拒绝。
2. tags/benchmarks 钩子与崩：evil list/dict 迭代造 `admin-tag`/admin 基准，secret tag/键骑行，重复 tag，巨 int 基准 `float()` 裸崩 OverflowError，整表物化。现 exact 容器、islice 封顶、去重、巨 int 先判。
3. 成本垃圾 default 回吐：存量值不可用时 nan/负数/secret default 原样成成本。现 default 同判定，垃圾读 0。
4. 时间戳 relabel/未来/evil：带时区时间被 `replace(tzinfo=UTC)` 改名不换算（+08 读成同钟点 UTC），9999 年未来照收，evil str strip 造日期。现 exact、aware 真换算 UTC、未来（>300s 容差）读 None。
5. price fact/timeout 巨 int 裸崩、secret error 骑行、evil kind：`10**400` 崩 `math.isfinite`，secret 形 error 原样回 verdict，evil-eq kind 过门。现 bit_length 先判、error 须判定标签、kind exact str。
6. discovery verdict evil-eq 与别名：status/shape 的 evil-eq 值造相等过门，plan/event/failure/status/shape/items 返回调用方 dict 别名可回填篡改。现 exact str 先判、全返回判定拷贝（items 深拷贝）。
7. params/difficulty/label secret 值骑行：无辜键下 secret 值（嵌套）进 IPC，secret difficulty 原样回 verdict，secret 错误标签上屏。现 params 全树 secret/unsafe fail-closed，difficulty 须判定标签，label 判定后回退中性。

## 验证
守卫 `tests/test_model_check_e_20261227.py` 先红 5 后绿 5；窄回归守卫+model a/b/c/d+discovery d/guards 60 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 provider 账号。
