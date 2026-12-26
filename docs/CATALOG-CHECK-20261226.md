# CATALOG-CHECK 20261226 目录判定面核查

唯一形状权威 `src/common/catalog_value.py`（label 写严读空/
enabled 只认真 True 与整数 1/principals 裸串是一个主体/
capabilities 裸串是一个能力/base_url http(s) 无凭证判定）。
哪台模型路由、哪项能力可跑、技能可否安装仍归既有门；
适配器目录判定归 TS 核心 `adapter.catalog`、技能库展示/
版本/安装状态判定归 `skill.library`，均已查一致未重做；
plugin/sandbox 已覆盖面未重做。本批只修目录本体形状判定，
fail-closed。

真缺陷与修复：
1. 模型目录 `catalog_from_store`：存量 `enabled:"false"`
   真值读成启用、停用模型进路由；`allow_owners="alice"`
   裸字符串逐字拆集，账号 `"a"` 可借 alice 的 Key、alice
   本人反而被拒；非 dict 行崩整目录、store 返回 dict/str
   逐键逐字迭代；list id/provider/model str() 化成 repr
   进路由档案；换行/超长 model、list base_url 原样骑行；
   重复 id 后行覆盖先行（可换归属）；owner list str() 化；
   `visible_to` 裸串与 `allow_unowned:"false"` 原样传 store。
   现逐行判定跳坏行、首 id 为准、裸串一个主体、垃圾
   allow_owners 谁都不授权、未知归属不进路由、base_url
   非 http(s)/带凭证整行跳过。
2. 模型可见性 `_visible`/`_usable`：`visible_to="alice"`
   子串命中 owner `"ali"`、`allow_owners` 同病、
   `allow_unowned:"false"` 真值放行无主 Key。现同走权威
   精确集合匹配、只认真 True。
3. 能力目录 `capability_catalog`：注册表一条坏行（能力/
   tool_id 非字符串、status 非 dict）崩整目录且空目录被
   缓存永久毒化（瞬时故障永不重试）；缓存列表原样返回，
   调用方改动毒化缓存。现坏行跳过保好行、构建失败不
   缓存、返回副本。`_validate_capabilities` 裸字符串
   `"read"` 逐字拆成未知能力、非字符串条目 join 崩；
   现裸串是一个能力、垃圾条目 400 形状错误。
4. 技能目录扫描 `scan_catalog`：inspect 返回非 dict 崩
   整扫；list name/version 等原样骑行进目录（安装状态
   合并再 str() 化成 repr 名匹配）；`has_scripts:"false"`
   读成有脚本；entrypoints 裸字符串原样骑行；error
   文本无界。现逐字段判定读空、旗标只认真 True/1、
   entrypoints 只收列表、error 封顶 500。
5. 安装状态合并 `catalog_with_install_state`：records
   非 dict 行崩、list name str() 化匹配、空名记录与空名
   目录条目互认已安装、重复名后行覆盖先行、skill_id/
   version str() 化。现坏行跳过、空名不匹配、首名
   为准、id/version 判定读空。

验证：守卫 `tests/test_catalog_check_guards.py` 先红
（权威缺失）后绿 6 passed；回归 model-routing-live +
dual skill-library 22 passed（`--noconftest` 主机高载
如实标注，终态以 CI 为准）。

登记残留：存量坏行跳过不回写清洗（删数据待 Hughes
批）；模型配置写面（create/update payload 判定）不在
本批；目录条目总数无上限（本地目录文件数既有口径）。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复、
真模型/真技能包安装。
