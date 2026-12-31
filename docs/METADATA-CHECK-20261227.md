# METADATA-CHECK 20261227

范围：技能记录 metadata / raw_frontmatter 残留面（create
passthrough、set_metadata、append_metadata_list）；identity/
event/capability/auth/cost metadata 已判定面未重做，探针先
实证。

真缺陷与修复（判定唯一权威 `src/common/metadata_value.py`，
委托 `log_value.judged_jsonable`）：
1. create metadata/raw_frontmatter 原样落盘：secret 键明文
   进文件、二十万字无界、非 JSON 值写盘 TypeError 裸崩、
   调用方 dict 别名回写记录。现判定有界副本（键≤64、
   文本≤2000、条目≤200），secret 键递归剥离，非 JSON 读
   None。
2. set_metadata 同类照收、key 换行照收。现 updates 全判定，
   垃圾 key 整批拒绝；篡改存量 metadata 写时清洗，旧
   secret 不再保留。
3. append_metadata_list：item 非 dict 照追加、keep 字符串
   崩/负数全留、存量 rows 字符串逐字拆。现 item 须 dict
   判定副本，keep 真整数 1..1000，存量非 list 读空。

验证：守卫先红 6 后绿 6 passed；回归 metadata+skill
library+surface 20 passed / 21 红为稀疏树缺 go-engine
二进制既有环境（`--noconftest` 高载标注，终态以 CI 为准）。

残留：存量坏行读面不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据；写时清洗不等于删除）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
