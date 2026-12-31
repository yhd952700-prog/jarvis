# GRANT-CHECK-M 2026-12-28

授权残留新形状；grant a-l 已判定面未重做，探针只临时目录实证。
判定仍归唯一权威 `src/common/grant_value.py`（影子折叠委托
principal_names，不另立副本）。24 家嘲讽常开到变态真狠。

## 真缺陷与修复
1. 同形字/Unicode 横线 secret 照骑 reason/evidence：西里尔
   `sк-`、U+2010/U+2011/U+2212 横线拼写过 exact 扫描。现
   `_split_secret` 判影子折叠+NFKC+横线归一副本；café/
   well-known 散文保留。
2. 连字展开绕长度帽：200 个连字字符在原始帽内判定，NFKC
   展开成 400 字符 canonical 身份。现 canonical 仍受
   256 帽。
3. 垃圾/重复前缀藏真行：10001 条 `;bad` 存量行吃光判定帽
   藏掉 alice（存量列表+同意 map），10001 条重复 alice 藏掉
   bob。现廉价形状预筛（注入分隔/斜杠/无实质行不吃帽）+
   原始行缓存去重，判定帽只计真判定行。
4. lease id 前导零第二拼写：`007` 跟踪为 lease 7 与规范
   `7` 并存。现拒绝。

## 验证
守卫 `tests/test_grant_check_m_20261228.py` 先红 4 后绿 4；
窄回归 grant a-m 58 passed + 初跑 5 红为稀疏树缺 sidecar
（补检出后复跑 5 passed），consent g/h/i/k+grant l/m
20 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。部署注意：同形/横线 secret 形 reason/evidence
今后拒绝，前导零 lease id 拒绝。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
