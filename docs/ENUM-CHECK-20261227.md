# ENUM-CHECK 2026-12-27

枚举残留 exact/secret/无界形状核查。首批（enum_filter
端点面）、filter/bool 已判定面未重做。

## 真缺陷（探针先实证）

1. **假 `.value` 属性冒充枚举**：各面手写
   `getattr(value, "value", value)`，任意带 `value` 属性的
   对象造 `admin` 照过 benchmark/github/confluence 枚举门。
2. **evil 子类钩子造规范词**：str 子类 `strip()`/`lower()`
   把 bogus 读成 admin（confluence/kernel/lifecycle）。
3. **evil 候选 eq 返回非规范值**：allowed 表中 evil-eq
   候选使 capability 成员判定返回输入 `bogus` 本身。
4. **子类骑行**：trace judged_enum_value 原样回吐 str 子类。

## 修复

新唯一权威 `src/common/enum_value.py`：
`enum_raw_or_none`（真成员 identity 核 + `_value_` 读取，
属性钩子永不跑；exact str/int，bool 永不）、
`canonical_enum_or_none`（exact 有界 allowed 表、回吐表内
规范候选）、`canonical_enum_folded_or_none`（exact 文本折叠）。

迁移面：benchmark/github/clickup/confluence/wordpress/
zendesk/cost/executor/goal/selfmod/shutdown/capability/
identity/factory/backup/kernel/lifecycle/trace/audit/
decision/enterprise 共 21 个 `*_value` 模块的枚举判定，
删各面手写 `getattr(value, "value")` 与成员判定。

守卫 `tests/test_enum_check_20261227.py` 4 passed。
存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
