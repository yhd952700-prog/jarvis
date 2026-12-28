# CLASSIFICATION-CHECK 20261228

分级残留新形状（sensitivity a-d/route/router已判定不重做），探针只临时
目录先实证 fail-open，判定仍归唯一权威 `src/common/router_value.py`，
不另立副本。24家嘲讽常开到变态真狠，本批还账点：in-confidence/
staff-only/class_2/英式未授权换个拼写就读不敏感可改走云端。

## 真缺陷与修复
1. commercial_in_confidence/in_confidence/cabinet_in_confidence/
   security_in_confidence、staff_only/employees_only/
   authorised_personnel_only、limited_access、
   controlled_unclassified、special_handling读不敏感。现留本机，
   protective_marking/dissemination_control/distribution_statement/
   handling_instructions键与bool键同判；staff_directory/
   employee_handbook不误判。
2. class_2/class2/category_2/grade2/rank_2、level_two/tier_three/
   grade_two/class_ii读不敏感。现按所带数字/词数判定留本机；
   class_0/level_0/tier_0/category_0不误判。
3. cloud_allowed=unauthorized/unauthorised/not_authorised/
   not_approved/unapproved/impermissible/ineligible/not_eligible/
   not_granted权限否定读放行。现留本机；authorised/true不误判。
4. patient_data/patient_information/payroll_data/compensation_data/
   credit_card_data/payment_card_data/national_identifier/
   employee_records/tax_records/bank_details/drivers_license/
   date_of_birth与客户资料/财务资料/薪酬资料/病历资料/身份证号/
   个人资料读不敏感。现复合判定留本机；patient_education不误判。
5. not_for_circulation/not_for_release/no_circulation/
   never_for_release读不敏感。现留本机；release_notes/
   circulation_list不误判。

## 验证
守卫 tests/test_classification_check_20261228.py 先红5后绿6 passed
（探针修前实证 fail-open）；窄回归 classification+sensitivity
b/c/d+route+router-f 33 passed（--noconftest标注，终态以CI为准）；
ruff F,E9净；premerge脚本不在稀疏树未跑如实；tests零删除。

残留：存量坏行不回写不删（Hughes已批删，须备份+清单+CI绿轮）。
未验：CI终态/全量conftest/常驻旧树/Windows真机/真账号。
