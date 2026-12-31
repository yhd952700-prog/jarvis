# SENSITIVITY-CHECK-D 20261228

残留敏感声明形状（a停线/b/c/route已判定不重做），探针只临时目录先实证
fail-open，判定仍归唯一权威 `src/common/router_value.py`，不另立副本。
24家嘲讽常开到变态真狠，本批还账点：medium分级/受规管数据/外文机密/
caveat键换个拼写就读不敏感可改走云端。

## 真缺陷与修复
1. medium/moderate/elevated分级、level_medium/sensitivity_medium/grade_2、
   grade/tier=medium读不敏感。现留本机；medium_roast/low不误判。
2. special_category_data/genetic_data/inside_information/official_sensitive/
   protected_a/protected_c/sbu/fyeo/amber_strict读不敏感。现留本机；
   amber_alert/genetic_algorithms不误判。
3. 外文机密 segreto/segredo/gizli/rahsia/poufne/fortrolig/konfidentiellt/
   luottamuksellinen/конфиденциально/εμπιστευτικό/गोपनीय/ลับ/bí mật
   读不敏感。现留本机。
4. caveat/dissemination/release/restriction/category键不认：
   caveat=eyes_only、dissemination=limited、release=restricted、
   sharing_restriction=no_external、data_category=special_category读不敏感。
   现留本机；sensitivity=limited不误判。
5. not_to_be_disclosed/shall_not_be_shared/controlled_dissemination/
   export_controlled_data/clean_team_only/outside_counsel_only/under_nda/
   burn_after_reading/do_not_retain/confidentiality_required读不敏感。
   现留本机，bool键同判。
6. cloud_allowed=only_local、remote_ok=false、third_party=false
   权限否定读放行。现留本机。

## 验证
守卫 tests/test_sensitivity_check_d_20261228.py 6 passed（探针修前实证
fail-open）；窄回归 sensitivity b/c/d+route+router-f 27 passed
（--noconftest标注，终态以CI为准）；ruff F,E9净；premerge脚本不在
稀疏树未跑如实；tests零删除。

残留：存量坏行不回写不删（Hughes已批删，须备份+清单+CI绿轮）。
未验：CI终态/全量conftest/常驻旧树/Windows真机/真账号。
