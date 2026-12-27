# HANDOFF-CHECK 20261227 交接核查

范围：恢复码交接残留面（`src/gateway/recovery_handoff.py`
write/take/purge/legacy notice/migrate/code_matches/selfcheck/state）
+ 本机证明交接令牌 bundle（`src/common/local_proof_ipc.py`）。
share/thread 共享话题交接、token-check-d 令牌生命周期已判定面
未重做，探针只临时目录先实证全中。判定唯一权威
`src/common/handoff_value.py`，严格 JSON/有界不跟链接读委托
`upgrade_value`，principal 委托 `principal_names`。

## 真缺陷与修复
1. **容器 code repr 骑行**：payload `code={"api_key":...}` 的
   repr 当恢复码返回；schema 不查、额外 secret 键骑行。现 exact
   wrapper/payload 形状、RC- 码形、principal 判定，垃圾删文件读 None。
2. **重复键复活过期文件**：`expires_at` 过去+未来双键后者胜照取。
   现严格解析重复键/NaN 拒绝。
3. **符号链接/无界读**：交接路径链接到外部文件照取、2MiB 照读。
   现有界不跟链接（链接本身删除、目标不动），selfcheck/migrate 同判。
4. **垃圾照写**：容器 principal/code 落盘。现写前判定 ValueError 零写入，
   合法往返不变。
5. **legacy notice 假值串**：`"false"` 读建议换新、schema 不查、双键翻转。
   现 exact True+schema+严格解析。
6. **交接令牌 fragment 注入**：容器 token repr、`&key=evil#x` 拼进
   控制台 URL fragment、双键/NaN expires 照收。现严格 bundle 判定，
   token 只认 urlsafe 字符集，垃圾 LocalProofUnavailable。
7. **evil manager/root/state 崩且 secret 外抛**：migrate/code_matches
   异常原文、篡改 state 计数崩/degradation repr。现中性 kept/False/0/空。

## 验证
守卫 `tests/test_handoff_check_20261227.py` 先红 6 后绿 6；
窄回归守卫+token-d+share+thread+recovery-hardening
27 passed/2 skipped/4 红（`--noconftest` 高载标注），其中
concurrent 单跑复绿，其余高载超时/OOM 未终态，终态以 CI 为准；
ruff F,E9 净。

残留：存量坏行读面清洗/删文件不回写（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows DPAPI/真机管道、真账号。
