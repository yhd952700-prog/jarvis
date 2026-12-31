# SENSITIVITY-CHECK-C 20261228

Hughes 批六块天花板 + 24 家对手嘲讽一直开。敏感核查续批 c：
a 停线、b 已判定面（critical/top_secret/classified/pii/敏感/机密
词表、数值/容器标记、影子重复键、classification 等键）不重做，
本批探针（只临时目录）实证残留 fail-open 后修，判定仍归唯一
权威 `src/common/router_value.py`，不另立副本。

## 真缺陷与修复

1. **传阅/转发禁令标记改走云端**：`do_not_circulate`、
   `not_for_distribution`、`forbidden_to_share`、`must_not_leave`、
   `never_circulate`、`no_forwarding` 读不敏感。复合判定动词集
   补 circulate/circulating/forwarding，否定集补
   not/forbidden/prohibited/denied/blocked/disallowed/banned；
   leave/leaves + not/never 同判。bool 键面同补
   circulate/forward，`stay_offline` 补 offline。
2. **外文/CJK 分类复合漏判**：`strictement_confidentiel`、
   `streng_vertraulich`、`muy_confidencial`、`極秘`、`기밀`、
   `不得转发`、`请勿外传` 读不敏感。词表补 JP/KR 与禁转发
   CJK，外文分类词入复合 token。
3. **超长填充埋标记**：5000 字填充 + `confidential`（前后皆然）
   超过判定界后读不敏感，敏感键值/键名填充同理。超长声明
   字符串与超长键 fail-closed 留本机，与 bytes 既有口径一致。
4. **protection/grade 键不认**：`protection=confidential`、
   `data_grade=high` 读不敏感。键表补 protection 与
   data/security/sensitivity/classification_grade；
   `protection=enabled`、`data_grade=a` 仍不敏感。
5. **复合许可否定值漏判**：`cloud_allowed=never_allowed`、
   `export_allowed=prohibited_by_policy`、
   `sharing=denied_by_admin` 读不敏感。否定判定补复合 token。

负例保持：public / non_sensitive / insensitive / local_news /
tlp_green / low / cloud_allowed=true / share_count=0 不敏感。

## 验证

守卫 `tests/test_sensitivity_check_c_20261228.py` 先红 5 后绿 6。
窄回归 redteam/router/sensitivity 既有守卫抽出复跑（--noconftest
高载标注，终态以 CI 为准）。ruff F,E9。premerge 脚本不在稀疏
树未跑如实。tests 零删除。

## 残留/未验

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：传阅/转发禁令、外文/CJK 分类、超长声明今后留本机。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
