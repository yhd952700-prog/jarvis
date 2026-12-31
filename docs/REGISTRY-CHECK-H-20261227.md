# REGISTRY-CHECK-H 20261227

范围：`src/models/registry.py` ModelRegistry 残留面（register 直构/kwargs、
重复索引、生命周期、list/get/compare、pricing overlay、磁盘合并、import）；
registry a–g、reload、export 已判定面不重做。探针只临时目录先实证全中。
判定仍归唯一权威 `clean_model_row`（`src/common/reload_value.py`），
严格 JSON 委托 `atomic_value.strict_json_loads`。

## 真缺陷与修复
1. register 无判定：容器 name 崩、secret 形 name 照登记落盘、status
   banana/max_tokens 负/temperature NaN/cost 负/tags 裸串/secret 指标键
   全照收并写出 NaN JSON。现写面 exact 判定，垃圾 ValueError 中性拒绝，
   绝不静默默认/钳制/截断成另一行；新登记只认 registered/active。
2. 重复 register 索引重复（get_by_name 同 id 两条）。现替换并清旧索引去重。
3. archived 可 activate 复活；索引 ghost 行 activate KeyError 崩。
   现 archived/deprecated 终态不复活，读面判定跳过 ghost。
4. get 返回活对象可篡改、unhashable id 崩、list evil-eq filter 全中、
   tags 裸串逐字匹配、compare secret 指标键骑行。现全 exact 类型 +
   篡改判定副本。
5. pricing 重复键 last-wins 换价、secret 形 model_id 照建条目；
   import 重复键换 cost。现严格 JSON 整文件拒绝、id 判定、条目封顶。
6. 磁盘合并原样保留 secret 行、内存 NaN 照落盘。现落盘/合并全经
   clean_model_row 清洗，allow_nan=False；状态文件重复键整文件拒绝，
   legacy NaN 值只清洗不回写（reload 契约保留）；文件有界 16MiB、
   行封顶、符号链接拒绝。
7. reload 判定本体 exact 化：evil 子类钩子、secret/bidi/控制文本、
   容器指标键不再骑行。

## 验证
守卫 `tests/test_registry_check_h_20261227.py` 先红 5 后绿 5；
窄回归 registry a/c/e/f/g + reload + 本批 35 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
