# REDTEAM-CHECK-L 20261228

红队续批：机密残留/空间残留/前科复打。探针只临时目录先实证。

## 打穿的洞与修复
1. 否定许可声明读不敏感改走云端：`cloud_allowed=false`、
   `allow_cloud=false`、`external_allowed=false`、`shareable=false`、
   `export_allowed="false"`、`cloud="forbidden"`。现 router_value
   唯一权威：cloud/external/shareable/export/sharing/public/
   distribution/disclosure 键 + 否定值（False/0/false/no/forbidden/
   denied/never/off/disabled/prohibited）即留本机；肯定许可仍不敏感。
2. 政府标记与 access 类键漏判：CUI、controlled unclassified
   information、for official use only、FOUO、NDA 词表补齐；
   access/audience/marking/data_label/banner/route/destination
   键与 label/access 等键 token 同判。public/unclassified 仍不敏感。
3. 空间相对路径百分号编码穿越：`%2e%2e/`、`a/%2e%2e/b`、
   `..%2f`、`%5c`、双编码 `%252e` 与环境展开 `$HOME`、
   `${HOME}`、`%USERPROFILE%` 照骑 rel_path/manifest。现
   space_value.rel_path_or_none 拒绝；合法 café/中文/.hidden 路径保留。

## 前科复打
深埋分类、eyes_only、do_not_share、CON 段、../ 穿越仍闭
（守卫第 4 例）；redteam 首批-j（除停线 g/k）+ router-e +
sensitivity-b + space-c + member-g 窄回归同跑。

## 验证
守卫 tests/test_redteam_check_l_20261228.py 先红 3 后绿 4 passed；
窄回归 57 passed（--noconftest 高载标注，终态以 CI 为准；
redteam-b 两例首跑因稀疏树缺 sidecar 失败，补稀疏后 4 passed）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；
CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号未验。
部署注意：否定许可/政府标记声明今后留本机；编码穿越路径拒绝。
