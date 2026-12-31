# SPACE-CHECK-D 20261228

空间残留影子/隐形/一致性形状；space 首批/b/c、company/member/wall/redteam-d 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/space_value.py`，影子折叠委托 principal 权威，不另立副本。

## 真缺陷与修复
1. 分隔符/驼峰影子 ownership 键：`space-id`/`space id`/NBSP/制表/点/斜杠/冒号/竖线/`spaceId`/`SPACEID` 拼写照骑 ownership meta，读作「未给 Space」落全局。现 canonical 键影子折叠后只留字母数字一身份，影子 ownership 键整份拒绝；真 `space_id`/无关键保留。
2. 行/布局分隔符双生键：行内 `space-id` 与真 `space_id` 并存双身份，布局 `theme-color` 与 `theme_color` 并存。现同一 canonical 判定，重复拒绝整行/整布局；café 保留。

## 验证
守卫 `tests/test_space_check_d_20261228.py` 先红 4 后绿 4；窄回归 space/company/redteam-d 40 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在树内未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：分隔符/驼峰影子键今后拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
