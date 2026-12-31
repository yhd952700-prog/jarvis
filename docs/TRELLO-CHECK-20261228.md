# TRELLO-CHECK 2026-12-28

范围：Trello 残留新形状；adapter-check-c 已判定面未重做。
判定仍归唯一权威 `src/common/trello_value.py`（secret 委托
distill 权威、公网 URL 委托 callback 权威），不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：第二身份、
secret 照发外部、影子键第二载荷、假成功、垃圾前缀藏真行。

## 真缺陷与修复（探针只临时目录先实证全中）

1. 身份第二拼写：`%61lice`/`&#97;lice`/`alice:ads.txt`/
   `(alice)`/`.alice`/`human:alice`/全角/`alice,bob`/
   `alice?x=1` 照作 id 与裸名并存。现 id 只认字母数字加
   `-`/`_`（`me` 保留）；fields 大小写重复拒绝。
2. secret 照骑：明文/拆分/全角 secret 与 PUA 影子字照进
   看板名/描述/评论/params/body/附件 URL 查询，读面
   name/labelNames/extra 嵌套拆分 secret 与 javascript:
   非 URL 键照骑，内网 metadata IP URL 照骑读面。现写面
   拒绝零调用、读面清洗读空、URL 公网判定同写面。
3. 影子更新键：`Closed`/`id_board`/`approvalId`/`Name`
   照作第二载荷键，desc+description 双发。现影子拼写
   拒绝，exact 拼写与 approval_id 不进载荷不变。
4. 假成功：`{"ok":"false"}`/0/[]/`{"Error":...}`/
   `{"errors":[...]}` 删除读真；update_check_item 与
   add_member_to_board 空应答读成功。现统一 bool 判定，
   空应答须 id 否则报错。
5. 垃圾前缀藏真：5000 条垃圾行吃光 rows 帽、2000 垃圾键
   藏 id。现有界扫描收集判定行、优先保留 id 等关键键。
6. 日期/路径/evil 数值：垃圾活动日期照骑读面、空格日期
   照发、path 查询 `boards?key=evil` 与真 auth 并存、
   evil float/int 子类钩子照跑。现日期读面判定、ISO
   严格形、path 无查询/空段/分号、数值 exact 类型。

## 验证

守卫 `tests/test_trello_check_20261228.py` 先红 6 后绿 6；
窄回归 trello+adapter-c+clickup+figma 29 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：secret 形文字今后
拒绝发送、影子更新键拒绝、id 只认字母数字 `-`/`_`。
如实未验：CI 终态、全量 conftest、常驻旧树、真 Trello
账号、Windows 真机。
