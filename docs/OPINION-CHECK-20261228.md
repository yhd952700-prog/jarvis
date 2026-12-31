# OPINION-CHECK 20261228

舆情残留新形状；monitor/sentiment 已判定面未重做，探针只临时目录先实证。
判定归唯一权威 `src/common/monitor_value.py`（身份委托 grant），TS 判定核心未动。
24 家嘲讽常开到变态真狠；还账点：空间换个拼写就是第二个、重复规则删一个全没、
影子关键词查不到、危险链接骑报告、下降读突增、双重否定读反。

## 真缺陷与修复
1. 空间/规则第二身份：`agent:`/`alice:ads`/`%61lice`/`CON`/`alice::$DATA`/
   `../alice`/`alice/bob`/`shared`/边缘点/双点照作空间；`human:` 折一身份，
   café/中文保留。存量影子行读面跳过，删除全角 id 够得着规范行。
2. 重复存量 id 列三份、删一个全删；影子关键词三份。现首判胜、删一留余，
   关键词影子去重（analyze 重复位置 quirk 保留）。
3. 影子关键词不命中：关键词折叠而文本不折，全角/不可见文本查不到；
   不可见关键词读 `g ood`。现匹配面同折叠、不可见丢弃。
4. 证据面：`javascript:`/`data:`/`ftp:`/协议相对链接与垃圾/9999 时间骑报告，
   数字 epoch（RSS 形状）反被丢。现 http/https 无凭证链接、epoch/ISO 时间。
5. 突增：factor<1 下降读突增、1e308 崩进核心拒绝、minimum=0。现 factor
   1..1e6、minimum>=1 判定拒绝。
6. 中文双重/程度否定读反（不得不/没有不满意读负、不太/未必满意读正）、
   `not only good but great` 读中性。现双重为正、程度为缺席、not only 不翻。
7. evil 子类钩子崩 sentiment/analyze/add/存量行。现 exact 类型判定拒绝/跳过。
8. 账本重复 JSON 键后写胜静默换规则、顶层 secret 每次保存骑行。现重复键
   损坏拒绝、重写只留 judged rules 形状。

## 验证
守卫 `tests/test_opinion_check_20261228.py` 先红 8 后绿 8；窄回归
opinion/monitor/dual-engine/cap9/emotion 33 passed，sentiment-b 2 红为稀疏树
缺 plugins 基线（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：命名空间/ADS/编码/设备/穿越空间与规则 id 今后拒绝，factor<1/
minimum=0 今后拒绝，危险链接/垃圾时间读 None。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/feed。
