# PII-CHECK-G 20261228

残留新形状（pii a–f、privacy/gdpr/redaction v25/leak/sensitivity 已判定面未重做；
探针只临时目录、假值先实证全中）。判定仍归唯一权威 `src/common/redaction.py`，
REDACTION_VERSION 25→26 触发旧日志重扫。

## 真缺陷与修复
1. 标注证件/单号照骑：学生/毕业/学位/退役军人优待/优待/老年/残疾人/土地/林权/
   船员/飞行员执照/发动机/外国人永久居留身份证/永居/绿卡/门诊/体检报告/挂号单/
   产品序列/设备/终端/航空酒店会员/理赔/借款合同/合同/快递单/运单/证券/股票/
   基金/期货标注值此前 mask+violations 双漏。现须冒号/是分隔同判，
   规则说明类散文（合同编号规则说明）不判。
2. 账号用户名照骑：支付宝/收款/付款/里程账号与 Google/Steam/钉钉/飞书/企业微信/
   豆瓣/百度/游戏/PayPal account 用户名形此前漏（支付宝只认邮箱/手机号形）。
3. 生物特征/户籍姓名照骑：虹膜/声纹/步态特征、户籍地/户口所在地/现居住地、
   户名/开户名/收款人、就读学校/班级/工作单位标注值。
4. 敏感属性照骑：失信/逾期/服刑记录、吸毒史、前科、案底、生育状况、哺乳期、
   性别、年龄、党派、入党时间、婚姻状态、欠款金额、资产总额、净资产、奖金、股权。
5. 英文证件照骑：national insurance number、tax id、routing number、sort code、
   visa/green card number、student/employee id、medical record/policy/claim number、
   card expiry、mother's maiden name、place of birth（须冒号，格式说明散文不判）。
6. 混淆邮箱/中文数字电话：邮箱艾特点形、句点分隔形，联系电话幺/洞口述形。
7. 字段键：student_id/employee_id/tax_id/sort_code/visa_number/policy_number/
   claim_number/medical_record/national_insurance/green_card 词元对，
   gender/age/school/securities/paypal/maiden/routing/tracking/waybill 词元，
   户籍/快递单/证券/学生证等中文键；file_name 仍保留，sort_order 不误伤。

violations 镜像同判全部新面。存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。

## 验证
守卫 tests/test_pii_check_g_20261228.py 先红 3 后绿 4；窄回归 pii 全批+
redaction-g/property+common redaction+knowledge pii 80 passed/1 skipped
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除（redaction-g 版本断言配套 25→26）。

部署注意：上述标注值今后掩码，旧日志按 v26 重扫一轮。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
