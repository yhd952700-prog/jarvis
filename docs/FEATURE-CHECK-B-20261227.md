# FEATURE-CHECK-B 20261227

特性核查续批 b：feature 残留影子/保留/一致性形状；首批
（裸串名单拆字、evil 冒充、secret/bidi、approval 垃圾、存量
作用域不扩宽）与 flag-check-b（NFD/NBSP 影子、CGJ/VS/tag/
非字符、空格拆分 secret）已判定面未重做，探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/feature_value.py`，
消费面 `src/common/feature_flags.py`。

真缺陷与修复：

1. 保留拼写冒充：`global_legacy`/`__unassigned__`/`role:*`/
   `principal:*` 照作 key/Space/subject。现拒绝（大小写/空格
   影子同判）。
2. 纯标点名照存；填充合法名被原始长度误杀。现须字母/数字/
   象形文字实质，原始扫描有界、规范长度仍封顶。
3. 组合标记拆分 secret 绕 exact 脱敏。现去标记 compact 同判。
4. 天文 percentage（int/Decimal/Fraction）事实文本崩溃/无界。
   现按界分类，(0,100) 内 floor(+1/2) 保桶比较精确。
5. verdict 编造：enabled 与 reason 不对账、额外键、approval
   篡改、undefined 与 flag_found 不一致照收。现 exact 键集
   + 一致性判定，define refuse_key 同对账。
6. 篡改 evil `__dict__` 子类 get 钩子运行；注册表无界。现
   exact dict 才读字段，新 key 封 10000（重定义仍许）。

验证：守卫 `tests/test_feature_check_b_20261227.py` 先红 4
后绿 4；窄回归守卫+首批+flag-b 12 passed、dual feature
flags+tech20 18 passed（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
