# PII-CHECK-H 20261228

残留新形状（pii a–g、privacy/gdpr/redaction v26/leak/sensitivity 已判定面未重做；
探针只临时目录、假值先实证全中）。判定仍归唯一权威 `src/common/redaction.py`，
REDACTION_VERSION 26→27 触发旧日志重扫。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 标注证件/户号照骑：护士执业证/药师资格证/会计证/建造师注册/特种作业操作证/
   预防接种证/健康证/食品经营许可证/卫生许可证/专利号/商标注册号/
   机动车登记证书/完税证明/采矿许可证/安全生产许可证/宽带账号/电费/燃气/水费/
   供暖户号/门禁卡/饭卡/校园卡/借书证/低保户编号标注值此前 mask+violations 双漏。
   现须冒号/是分隔同判，规则说明类散文（专利号查询方法）不判。
2. 取件码/车位照骑：取件码/快递柜取件码/车位号标注值。
3. 健康敏感照骑：视力/血压/血糖/基因检测结果/心理咨询记录/伤残等级/残疾等级。
4. 贷款财务照骑：房贷/车贷/贷款余额、贷款金额、信用卡额度/欠款、公积金/医保/
   养老金账户余额、退税/个税金额。
5. 英文证件照骑：voter id、aadhaar、PAN card、medicare/medicaid、veteran id、
   DEA/NPI number、EIN、ITIN、security code、diagnosis code、prescription number、
   health insurance/member/group/subscriber/case/docket/inmate/booking 编号；
   cvv/bank pin 此前掩码但 violations 沉默，现同判。格式说明散文不判。
6. 英文姓名/健康/记录照骑：emergency contact、beneficiary name、account holder、
   blood pressure、arrest record。
7. 字段键：voter/medicare/medicaid/aadhaar/beneficiary/prescription/ein/itin/
   inmate/docket/subscriber 词元，case_number/group_number/member_id/
   health_insurance 词元对，宽带/取件码/门禁卡/监护人/房贷等中文键；
   file_name 仍保留。

violations 镜像同判全部新面。存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。

## 验证
守卫 tests/test_pii_check_h_20261228.py 先红 3 后绿 4；窄回归 pii 全批+
redaction-g/property+common redaction+knowledge pii 84 passed/1 skipped
（--noconftest 高载标注，补 sidecar 稀疏后知识面全绿，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除
（pii-g/redaction-g 版本断言配套 26→27）。

部署注意：上述标注值今后掩码，旧日志按 v27 重扫一轮。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
