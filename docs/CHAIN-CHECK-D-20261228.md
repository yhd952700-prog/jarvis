# CHAIN-CHECK-D 20261228

链核查续批 d：边缘/编码/垃圾前缀/拆分 secret 残留。
chain 首批/b、delegate a–e 已判定面未重做，探针只临时
目录先实证全中。判定仍归唯一权威
`src/common/chain_value.py`（形状委托 principal 权威、
secret 委托 discovery/grant 权威，本地弱表删除）。

## 真缺陷与修复

1. **边缘/编码第二身份**：`.alice`/`(alice)`/`../alice`/
   `a//b`/`&#97;lice`/`%61lice`/`alice:ads.txt`/`conin$`/
   `CON`/`alice,` 照作链 id 与裸名并存（delegate 层已修、
   链层未修）；`global-legacy`/`unassigned`/`null`/`none`/
   `n.u.l.l` 保留拼写照收。现形状+边缘+Windows 别名委托
   principal/path 权威拒绝，保留 squashed 判定；alice/
   alice smith/café/llama3:8b/jarvis.memory.search 保留。
2. **拆分 secret 照骑**：`s,k-…`/`&#115;k-…` 照进 id/文本/
   记录键值（本地 compact 表只去少数分隔符；grant 权威
   ci39 后删全部标点连 canonical `-` 一并删，`s,k-…` 永不
   重组 `sk-…`，delegate-e 守卫在 integration 头 3 红）。
   现 grant 补删非 canonical 标点变体，chain secret 委托
   discovery 权威，本地弱表删除。
3. **影子空白算法**：NBSP/U+3000/VT/FF/CR/LF 填充的
   `sha256` 照收为声明算法。现只剥 OWS。
4. **垃圾前缀藏链**：10000 条垃圾吃光链扫描帽，链中真
   id 藏没。现扫描 100000 收集判定项至 10000。
5. **记录双面**：自带 `prev_hash` 被静默覆盖、影子
   prev_hash 与真链节并存、实体重复键（`a`+`&#97;`）
   并存、secret 键/值照进 canonical。现全拒绝。
6. **mixin 篡改假 valid**：记录删空 beside 存活链读
   valid、int/str 键碰撞、evil 键 `__str__` 排序、
   `to_dict` 抛错崩 verify 并回显。现空记录只认空链、
   exact dict/str 键、抛错 fail-closed 不回显。

## 验证

守卫 `tests/test_chain_check_d_20261228.py` 先红 6 后绿
6 passed；窄回归 chain 首批/b/d + delegate b–e/guards
42 passed、grant g/h/j/k + discovery f/g 31 passed
（`--noconftest` 高载标注，终态以 CI 为准；hash-chain
p08 稀疏树缺 scripts 收集错、shared-registry 4 error
sidecar 不可用，皆稀疏基线）；ruff F,E9 净；tests 零删除。

## 残留

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：边缘/编码/保留链 id
今后拒绝，影子空白算法拒绝，含 secret 的链记录拒绝
建链/verify 读假，空记录 beside 存活链读假。未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号委派。
