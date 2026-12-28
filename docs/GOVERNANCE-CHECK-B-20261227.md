# GOVERNANCE-CHECK-B 2026-12-27 治理核查续批

范围：治理残留面——外部资料围栏正文、governance_value exact
形状、存量状态文件形状/表界、工具裁定一致性、撤销/释放/
暂停读、凭据 findings 界。governance-check 20261226、
threat-check-b、owner-check-b 已判定面未重做，探针只临时
目录先实证全中。判定扩唯一权威
`src/common/governance_value.py`。

## 真缺陷与修复
1. **围栏正文伪造**：正文含【外部资料结束】后跟指令，指令落
   围栏外。现正文开始/结束标记中和，指令留围栏内作参考。
2. **evil 子类钩子**：str 子类 strip/split 返回 secret 作
   gov_key/source/actor、list 子类造 prompt part、float 子类
   时间戳。现全 exact 类型，垃圾读空/None，钩子不跑；
   inspect/scrub 只认 exact 文本。
3. **状态文件假全清**：非 dict（[]/"hello"/123）读运行中；
   重复键 `paused_all/estop.active` 后者胜翻暂停/急停；额外
   api_key 键进 status 并再落盘。现非 dict/重复键 fail-closed
   急停，只留已知键，文件 4MiB 有界读（grant-check-d 同轮并入）。NaN/Infinity 常量仍
   字段级清洗（20261226 口径不回退）。
4. **表无界+脏键**：paused/claims/whitelist 5000 行、bot/tool
   换行 secret 键照骑行。现各表封顶 1000、键全 gov_key
   判定，溢出 paused_all/whitelists_invalid fail-closed，
   不静默解暂停。
5. **工具裁定不一致**：category=banana 照收、
   external_send+high_risk=false 放行高危、额外 secret 键
   骑行。现 exact {category,high_risk}、类别词表、一致性
   对账，垃圾 503 fail-closed。
6. **撤销造空名单**：默认 Bot revoke 物化显式空名单锁死全部
   通用工具。现无显式名单撤销零变更。release 不存在 claim
   假成功，现 not_claimed 如实 False。
7. **findings 无界**：20000 凭据 20000 findings。现报告封顶
   1000，scrub 全量替换不漏尾。
8. **子串暂停读**：paused_bots 篡改成字符串时 "ali" 子串命中
   "alicebob"、容器 bot_key 照查。现 exact dict+判定键。
   另：check_execution 理由只回判定键；审计/暂停通知侧信道
   抛错不再把已落盘变更误报失败。

## 验证
守卫 `tests/test_governance_check_b_20261227.py` 先红 6 后绿
6 passed；窄回归守卫+governance-check/governance/
governance-control/dual governance-dispatch **52 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号/真 sidecar
裁定（裁定一致性以注入裁定实证）。
