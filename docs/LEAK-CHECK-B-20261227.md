# LEAK-CHECK-B 2026-12-27 泄漏核查续批登记

判定扩既有唯一权威 `src/common/redaction.py`（脱敏+自检）与
`src/common/leak_scan.py`（导出闸）；leak-check 首批、scan 两批已判定面未重做。
REDACTION_VERSION 12→13，升版触发旧日志按新规则重扫一轮。探针假值、临时目录。

## 真缺陷与修复（探针先实证，三面全漏）
1. **厂商令牌漏**：SendGrid `SG.x.y`、Shopify `shpat_`、Square
   `sq0atp-/sq0csp-`、Facebook `EAACEdEose0cBA`、Google refresh
   `1//0...`、Twilio `SK+32hex` 脱敏/自检/导出闸全漏。现三面同补。
2. **PGP 私钥块漏**：`BEGIN PGP PRIVATE KEY BLOCK` 不匹配
   `PRIVATE KEY-----` 结尾，密钥体原样。现认可选 ` BLOCK`。
3. **空用户 URL 口令漏**：`redis://:pass@host` 用户名为空不匹配
   userinfo 规则。现用户名可空。
4. **Bearer 无空格/Authorization ApiKey 漏**：`Bearer:token`、
   `Authorization: ApiKey token` 后者只遮方案词、令牌残留。现同判。

## 验证
守卫 `tests/test_leak_check_b_20261227.py` 先红 4 后绿 5；
回归 leak/scan/redaction 共 25 passed（`--noconftest` 高载标注，终态以 CI 为准）。

## 残留
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；
CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
