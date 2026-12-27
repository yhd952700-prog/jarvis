# CONFIG-CHECK-B 20261226 模型配置核查（续）

范围：catalog-check-b 已覆盖 create/update 写面形状，不重做；
本批查残留：verified/default 权威、备份导入导出、失败写凭证、
存量/容器读面。探针先实证后修，形状判定委托既有唯一权威
`src.common.catalog_value`，不新建第二权威。

## 真缺陷与修复（src/ai/model_config.py）

1. **假测通**：`mark_verified(ok="false"/1)` 真值读成测通，
   可解锁设默认。现只有真 `True` 写时间戳。
2. **越权设默认**：受限视角 `set_default` 不查目标归属，
   alice 可把 bob 的模型设为全局默认。现目标不可见 403。
3. **禁用占默认**：首个模型禁用创建仍 `is_default=1`。
   现禁用不占默认位。
4. **备份导入照收**：evil provider、javascript: base_url、
   timeout 垃圾、enabled/is_default="false" 全落库且读成
   启用+默认（多默认并存）。现导入行过同一 `_validate`
   判定，坏行跳过，extra 键不入表，导入默认清旧默认。
5. **导出 owners 裸串拆字**：`owners="alice"` 拆成字符集，
   导出 a 的行、漏 alice。现 `principals_or_empty` 一人一串。
6. **掩码覆盖真 Key**：`import_plaintext_secrets` 把
   `****` 写进 vault 覆盖真 Key，未知 id 留孤儿凭证。
   现掩码/空白垃圾拒绝、id 判定、行不存在不存。
7. **失败写动凭证**：重名 create 留孤儿 vault 凭证；
   重名 update 先覆盖旧 Key 才失败。现重名预检在存凭证前，
   create 插入失败清理 vault。
8. **容器 id 崩面/存量垃圾**：resolve/get/delete 传 list
   ProgrammingError；存量 enabled/is_default="false" 读真、
   timeout/base_url 垃圾骑行。现 id 判定、读面清洗
   （假值读关、垃圾 timeout 读 120、坏 base_url 读 None），
   resolve 不支持 provider/空模型/禁用读 None，审计不 repr。

## 验证

守卫先红 6 后绿 6 passed；回归 config+catalog 两批
16 passed（`--noconftest` 高载如实标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；
未验 CI 终态、全量 conftest、常驻旧树、真 provider。
