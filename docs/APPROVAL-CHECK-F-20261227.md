# APPROVAL-CHECK-F 2026-12-27 审批核查续批 f

范围：唯一权威 `src/common/approval_value.py` 本体残留
exact/secret/无界形状。center/gate/b2/c/d/e、decision/host、
principal 已判定面不重做。探针只临时目录先实证，存量坏行
不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。

## 真缺陷与修复

判定仍归唯一权威，secret 形委托 `session_value.secret_shaped_text`
（redaction 权威），无第二判定：

1. **evil str 造形**：str 子类 `strip/lower/upper` 把垃圾造
   `approved` 状态/审批 id、secret 形 subject/space。现 exact
   str、原始长度先判（cap+1024），status/risk/id/subject/action/
   space 全 exact。
2. **secret 骑行**：secret 形 subject/action/space/identity/
   target、呈现 text/body、存量 clean subject/action、rule
   title/targets、binding kind、decision extra 值（含嵌套）
   原样上屏/落盘。现全拒绝或读空/invalid，合法文本不变。
3. **evil 容器/数字造形**：`__eq__` 恒真对象冒充空 scope
   identity 继承 legacy 可见性；list 子类 `__iter__` 造
   admin target；dict 子类 `get` 造 binding/rule/scope/host
   summary；int 子类比较/`__float__` 造 count/epoch/amount_cap。
   现 exact dict/list/tuple/int/float + unbound `dict.get`。
4. **无界扫描/垃圾 cap**：20 万空白 subject、20 万字 target
   整段扫描；evil/天文 cap 扩宽呈现界。现原始长度先判、
   clean 面有界切片、cap exact 判定 1..5000。

## 验证

守卫 `tests/test_approval_check_f_20261227.py` 先红 5 后绿
5 passed；窄回归守卫+e/d/c/b2/首批+reversibility
43 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行只清洗/跳过不回写不删。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号审批。
