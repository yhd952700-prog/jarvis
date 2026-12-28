# PII-CHECK-D 20261227
唯一权威 `src/common/redaction.py`（REDACTION_VERSION 20→21，升版触发旧日志重扫）。
探针（临时目录）实证残留：台湾身份证号、英文 plate 标签中文车牌·分隔、
联系人是/收件人空格/寄件人两字名/客户姓名/负责人姓名、加密钱包标注值
（ETH/BTC）与无标注 bech32、度分秒坐标与 lat/lng 分写、美式括号电话与
英文电话标签无冒号、00 国际前缀、学号/工号/员工编号/军官证号标注值，
此前脱敏漏遮且 `pii_violations` 自检假干净。现标注表+强形状无标注
（bech32/度分秒对）+自检独立同判+字段名（wallet/学号/工号等）同修。
裸 ETH 0x40 与 git SHA 歧义只认钱包标签；无分隔散文（负责人已确认）、
phone model、wallet balance、latency 等良性保留（守卫断言）。
守卫 `tests/test_pii_check_d_20261227.py` 先红 3 后绿 4；窄回归 pii
全批 19 passed、redaction-d+leak-d+screen-privacy+iban 16 passed/1 skipped
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
