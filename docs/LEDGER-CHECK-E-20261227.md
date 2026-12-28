# 台账核查续批 e 2026-12-27

范围：唯一权威 `src/common/ledger_value.py` 本体残留
exact/secret/无界形状；ledger a 财务 / b 记账+升级+
selfmod / c 经济批量 / d ops drilldown 已判定面未重做，
探针只临时目录先实证全中。secret 形委托
`session_value.secret_shaped_text`，无第二判定。

## 真缺陷与修复

1. **evil 子类造形**：str 子类 `strip()` 把垃圾造
   `admin` 账户名，int 子类比较钩子把 10^30 造合法
   金额、99999 造合法年份，evil-eq 冒充 pricing
   status，evil float 造金额 999。现全 exact 类型，
   原始长度先判（cap+1024），钩子永不运行。
2. **secret/不安全文本骑行**：secret 形账户/空间/
   标签/商户/路径/模型/drill 字段原样进台账与呈现，
   Cf（词连接符等）/孤 surrogate 同骑。现
   `_clean_text` 拒 secret 形与 Cc/Cf/Cs/Zl/Zp
   （ZWNJ/ZWJ 保留人名合法用法）；OCR/reason 同判，
   导出名 secret 形读空、unsafe 字符空格化、封 1024。
3. **account_ids 未判定**：裸串 secret/5000 字照成
   筛选集，evil list `__iter__` 造 `["admin"]`，条目
   secret/长/换行照进 IN 集。现裸串与条目逐个
   `ledger_id_or_none` 判定（空串 legacy root 保留）、
   去重封顶，垃圾读空集 fail-closed 不读未筛选。
4. **detail 别名无界**：调用方 dict 原样别名返回，
   secret 键/值、敏感键名（api_key 等）、巨 int、
   2000 键×1000 字全骑行。现有界 plain 拷贝
   （深度 8、节点 10000、字符 1M、exact 标量/容器、
   有限 float、int <10^64），存量篡改读 {}。
5. **存量文本呈现骑行**：`stored_text_or_empty` secret/
   巨串原样上屏。现 exact、封 5M、secret/unsafe 读空。
6. **巨 int 崩 money**：`ledger_money_or_none(10**400)`
   float 转换 OverflowError 裸崩。现 int 封 <10^64
   fail-closed，round6 串契约保留。
7. **batch 无界物化/evil 行**：生成器整段 list 后才
   查界，list 子类行钩子造行。现 islice 封顶物化、
   只认 list/tuple/迭代器、行 exact list/tuple。

## 验证

守卫 `tests/test_ledger_check_e_20261227.py` 先红 5
后绿 5；窄回归守卫+ledger a/b/c/d 84 passed
（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes
已批删，须备份+清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号台账。
