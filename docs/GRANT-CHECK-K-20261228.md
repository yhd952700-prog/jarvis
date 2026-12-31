# GRANT-CHECK-K 2026-12-28

授权核查续批 k。grant a-j、consent/permission 已判定面不重做；
探针只临时目录假值先实证全中。判定归唯一权威
`principal_names`（命名空间）/ `grant_value` / `permission_value`，
permission 面重复命名空间表删除改委托 principal 权威。
24 家对手嘲讽常开，本批还账点：授权身份换个分隔符就是第二人、
存量规则表能把每次读取拖十秒。

## 真缺陷与修复
1. 分隔符命名空间第二身份：`agent.alice`/`agent;alice`/
   `agent@alice`（及 human./owner;/system@）照作 grant 身份与
   裸名并存，permission/owner 早已拒绝。现 principal 权威统一
   拒绝；`agent-alice`/`agent_alice`/邮箱形/café 保留。
2. ADS/百分号词影子：`alice:ads`/`alice:$DATA`/`pay%5finvoice`/
   `alice%2ealice` 照骑 grant 身份。现拒绝；裸 % 散文保留。
3. 工具设备段：`CON/search`/`alice/CON`/`a/COM1` 照骑工具名，
   id 面早已拒绝。现任一段设备茎拒绝；vault/entry 保留。
4. 垃圾 stricter 决策：stricter("garbage","auto") 读 auto。
   现未知决策 fail-closed deny。
5. bytearray/memoryview 声明掩盖：`bytearray(b"payment")`
   声明读无声明、保留操作降级。现同 bytes 扫描，有界。
6. 存量扫描无界：50k 条篡改 rules 每读 secret 扫描约 10s、
   50k grants/evaluation 同类。现 rules 保护性 deny/ask 廉价
   收集 wherever、昂贵判定有界（auto 超额丢弃 fail-closed，
   filler 掩不住 deny）；grants 已知类目廉价预筛后全判定；
   evaluation 超 10000 读 None 门拒绝；id 集合不再整表复制。

## 验证
守卫 tests/test_grant_check_k_20261228.py 先红 5 后绿 5；
窄回归 grant/permission/consent 既有 21 文件抽出 + k
148 passed，principal/owner 抽出 99 passed + 2 抽取路径
假红（worktree 内复跑 4 passed）（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树
未跑如实；tests 零删除。

## 残留/未验
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：分隔符命名空间/ADS/百分号词 grant 身份今后拒绝，
存量此类行读面跳过；超大存量 rules/grants/evaluation 读面
有界、超额 auto 丢弃。CI 终态/全量 conftest/常驻旧树/
Windows 真机/真账号未验。
