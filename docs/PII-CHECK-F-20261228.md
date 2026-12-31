# PII-CHECK-F 20261228

残留标注 PII 形状（探针只临时目录、假值先实证全中；判定唯一权威
`src/common/redaction.py`，REDACTION_VERSION 24→25，旧日志重扫）。

真缺陷与修复：
1. 社保卡号照骑（社保标签不认卡号后缀）；准考证/结婚证/离婚证/
   营业执照/就诊卡/出生证明/户口簿/退伍证/警官证标注值照骑；
   军官证中文编号（军字第…号）照骑。现标注表同判。
2. 籍贯/出生地、B站UID/Telegram/Instagram/Discord/Line/Skype/
   知乎账号、设备ID/device id/IDFA/广告标识照骑。现标注同判。
3. 敏感属性照骑：性取向/健康状况/病史/过敏史/用药记录/残疾
   状况/孕期/吸烟史/饮酒史/犯罪记录/违法记录/征信记录；存款/
   负债/信用评分/芝麻信用照骑。现冒号标注同判，无标注散文不判。
4. 英文 driver license / NHS number / SWIFT code / BIC 照骑。
5. 自检镜像缺口：空格分隔身份证、passport no 掩码面已遮但
   pii_violations 不报。现镜像同判；新标注全部镜像。
6. 字段键：籍贯/准考证/存款等中文键、telegram/instagram 等
   英文词元、device+id 组合键整值掩码。

验证：守卫 tests/test_pii_check_f_20261228.py 先红 3 后绿 4；
窄回归 pii c/d/e/f+redaction-g+property 25 passed/1 skipped、
leak-f+privacy g/h+vault-log 15 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑；
tests 零删除（redaction-g 版本断言配套 24→25）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
