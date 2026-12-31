# SENSITIVITY-CHECK-E 20261228

残留敏感声明形状（a停线/b/c/d/route/classification已判定不重做），探针只
临时目录先实证 fail-open，判定仍归唯一权威 `src/common/router_value.py`
（包裹/leet影子词委托 retention，不另立副本）。
24家嘲讽常开到变态真狠，本批还账点：包裹/leet/变体拼写、特殊类别数据、
exec-only受众、禁训练/下载权限否定换个拼写就读不敏感可改走云端。

## 真缺陷与修复
1. c0nfidential/confidential。/«confidential»/confidential•/
   top•secret/do•not•share/do密not密share读不敏感。现影子词委托
   retention + 非ASCII分隔折叠同判；cafe/alice密bob不误判。
2. precise_location/location/minors/children/union/political/
   religious/sexual/racial/criminal数据、bank_statements/
   tax_returns、controlled/regulated_data、juvenile_record读不敏感。
   现留本机；children_book/union_station/political_science/
   bank_holiday/tax_tips不误判。data_type=customer/
   record_type=medical、contains_customer_data同判。
3. executives/board/management/leadership/named_individuals/
   recipient_only、off_the_record/chatham_house/legal_privilege/
   litigation_hold/expunged/background_only/unreleased_product
   读不敏感。现留本机；board_game/executive_summary不误判。
4. no_ai_training/do_not_train/not_for_training/
   training_prohibited及bool键opt_out/exclude_from_training读不敏感。
   现留本机；training_data/model_training_tutorial不误判。
5. 私密/涉密/禁止分享/禁止复制/禁止下载/仅限本人/仅供本人/部外秘
   读不敏感。现留本机。
6. ai_training/model_training/training/use_for_training/download/
   copy/print/forwarding/subprocessor/cross_border_allowed=false
   权限否定读放行。现留本机；download_count/training_count=0不误判。

## 验证
守卫 tests/test_sensitivity_check_e_20261228.py 先红6后绿7 passed；
窄回归 sensitivity b/c/d/e+route+router-f+classification 40 passed，
redteam i/l/n/p 22 passed（--noconftest标注，终态以CI为准）；
ruff F,E9净；premerge脚本不在稀疏树未跑如实；tests零删除。

残留：存量坏行不回写不删（Hughes已批删，须备份+清单+CI绿轮）；
字母分级（l2/class_b）与裸source_code/pre_release/minor歧义未自创门槛。
未验：CI终态/全量conftest/常驻旧树/Windows真机/真账号。
