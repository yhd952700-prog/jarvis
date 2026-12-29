# PII-CHECK-I 20261228

Sole authority `src/common/redaction.py`, REDACTION_VERSION 29->30.
Probe (temp dir, fake values): 103/117 labelled shapes leaked mask
and/or violations; after fix 0/117, benign prose kept.

Fixed: CN 报名/献血/出生医学证明/户口本户号/无犯罪/征信报告/
水电燃气表/物业停车月卡/无人机/烟草医疗器械药品食品排污取水
探矿施工预售网签/银行交易转账退款提现充值流水单号; 家属姓名/
曾用名/担保人姓名电话/籍贯鞋码三围近视手术疫苗掌纹笔迹/
花呗借呗信用卡账单征信评分信用分 (labelled typo values too);
门锁/保险柜密码 violations mirror. EN birth/marriage/death/
naturalization certificate, alien registration, safe deposit box,
alarm/gate/garage code, locker combination, frequent flyer, hotel
rewards, library/gym/union membership, tax lien, VA file, military
service, background check, 401k/IRA/health-savings/pharmacy/loyalty/
draft/adoption/trust/driver-license/vehicle-registration/license-plate/
social-insurance/health-card/student-loan/mortgage/checking/savings/
brokerage/retirement account numbers; sexual orientation, gender
identity, pregnancy, mental-health diagnosis, HIV, genetic test,
biometric template, face recognition, voiceprint, DNA profile,
security clearance, credit score. Obj key tokens/pairs/CN mirrored.

Guard tests/test_pii_check_i_20261228.py red5 green5; narrow
pii a-i + redaction g/i + leak g 60 passed (--noconftest, high load,
CI terminal); ruff F,E9 clean; premerge script not in sparse tree.
Deployment: rescan old logs at v30. Stock bad rows not deleted.
Unverified: CI, full conftest, resident tree, Windows, real accounts.
