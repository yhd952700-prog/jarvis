# 能力核查续批 b 2026-12-27

范围：能力残留面——`capability_value` exact 形状、能力注册表
存量篡改/索引/别名形状；首批 20261226 授予本体、intel
capabilities、e11 restore/preview 已判定面未重做。探针只
临时目录先实证全中。判定唯一权威 `src/common/capability_value.py`，
metadata 脱敏委托 `log_value.judged_jsonable`、保留键委托
`shell_value`，不另立副本。

## 真缺陷与修复

1. **evil 子类钩子照跑**：str 子类 `strip()` 返回 secret 作
   单行/文本/token 判定值，evil-eq 冒充枚举、伪造 `.value`
   对象冒充 scope，evil int 让天数 99999 过关，evil set
   迭代造动作。现全 exact 类型判定，枚举只认 Enum 成员或
   exact 文本，代理字符拒绝。
2. **metadata 无界/secret 骑行**：列表内 `api_key`、十万字
   文本、evil dict `items()` 造 secret 全照收。现 exact dict
   封顶 + judged_jsonable 全深度脱敏封顶 + 保留键剥离。
3. **篡改存量升权**：存量条目 scope 直改 L1→L7 后
   `check_scope(L7)` 照放行；status 改字符串崩
   `AttributeError`、deprecate/count 照认。现登记/生命周期
   变更时封印 grant 指纹，读面原始形状+指纹双核，篡改
   读不存在、绝不放行不崩。
4. **篡改 copy/query 崩与拆字**：metadata 改列表 lookup
   崩、dependencies 改裸串拆 a/b/c、tags 改裸串 query
   照匹配。现 `_copy` 重判定构造，篡改行 query/索引
   全跳过。
5. **别名/索引篡改骑行**：别名改列表原样回吐、索引桶
   改裸串逐字迭代。现别名封印对账、桶 exact set 封顶。

## 验证

守卫 `tests/test_capability_check_b_20261227.py` 先红 3 后绿 3。
窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）。
存量坏行读面跳过不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号未验。
