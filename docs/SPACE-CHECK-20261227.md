# SPACE-CHECK 2026-12-27

范围：Space 本体残留面——权威 company/Space store 建/改名/读/列/删/配对校验/legacy 映射、legacy 协作空间 store 建/读/列/删/成员/任务墙、收敛 adapter principals/解析/回填迁移。member/role/wall payload 已判定面未重做，探针只临时目录先实证全中。判定唯一权威 `src/common/space_value.py`（principal 委托 principal_names、id 委托 member_value、label 委托 catalog_value、intro/task 委托 wall_value、角色委托 company_space.roles）。

## 真缺陷与修复
1. 公司/Space 名无界/换行照落、evil 子类钩子崩且 secret 外抛、rename 容器崩。现 256 单行判定，垃圾 ValueError 零写入，钩子不跑。
2. 容器 company/space/legacy id 绑参崩（ProgrammingError）、validate 容器/evil 崩、put_legacy_map 容器崩。现 id 判定，读面干净落空、写面拒绝、配对垃圾 LookupError。
3. 存量垃圾行原样回吐：blob 名、role: owner、inf/text epoch、5k 名进 list/get/list_companies/list_all。现规范行才可见，垃圾行跳过 fail-closed 不回写不删，epoch 垃圾读 0.0。
4. legacy 容器名/intro secret repr 落库、十万字名、容器 task 标题 repr 落库、evil status 钩子崩。现 name/intro/title/person/status 全判定。
5. legacy add_task status/assignee 两列写反（status=负责人、assignee=todo）。现写正；存量写反行读面无歧义时换回，不回写。
6. adapter 裸串 principals 逐字拆：principals="alice" 见账号 a 的 Space。现裸串是一个主体，容器条目丢弃；垃圾 space_id 干净落空。
7. migrate dry_run="false" 假干跑、一行垃圾 legacy 名/id 拖垮整批。现只有真 True 干跑，垃圾行计数明示跳过（spaces_skipped_invalid_name/id）。

## 验证
守卫先红 6 后绿 6 passed。窄回归与 ruff/premerge 见 journal（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；写反任务行 status 与 assignee 均在词表内时无法无歧义换回，按 wall 判定读。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
