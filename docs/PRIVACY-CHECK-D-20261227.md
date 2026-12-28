# PRIVACY-CHECK-D 20261227 隐私核查续批 d

范围：隐私残留面 `src/security/data_protection20.py` 身份字段嵌套
明文/secret 形值/轮换垃圾行/嵌套无界扫描/伪造链续链。首批、
privacy-check、privacy-check-b 已判定面未重做，探针假值临时目录
先实证。判定扩唯一权威 `src/common/privacy_value.py`，secret 形
委托 `redaction.contains_secret`。

真缺陷（探针先实证）：
1. 身份字段嵌套明文豁免：`meta.key_id.api_key` 藏在身份字段名下
   照进审计链，轮换元数据同豁免。现身份豁免只认 exact 文本
   标量，容器值照样递归判定；旧守卫 key_id 容器断言改拒绝
   （断言不降）。
2. secret 形值骑行：良性字段名下 secret 形文本（键或值）照进
   审计链落盘回吐，secret 形 key_id/space_id 照回显。现
   judged_record 全文本判定、judged_key_id/space_id 拒
   secret 形。
3. 轮换垃圾行静默跳过：非 dict 行/space 垃圾行被丢弃，该密钥
   永不轮换（fail-open）；他 Space 明文字段阻断本 Space 计划。
   现垃圾行拒绝、他 Space 行隔离跳过不阻断不泄漏。
4. 嵌套分支无界扫描：分支嵌套记录判定遍历无节点上限（探针
   26 秒+），宽表扫描无界。现记录/明文扫描节点预算封顶，
   文本/整数有界，超限 fail-closed。
5. 伪造链/跨 Space 续链：尾哈希格式对即可续伪造链，他 Space
   记录可混入本链。现追加前整链验真+同 Space 对账，伪造/
   跨 Space 拒绝。

验证：守卫先红后绿 4 passed；窄回归 privacy 四批 20 passed，
candidate20 17 passed，security6+cluster+screen 15 passed/
1 skipped/1 红为稀疏树缺 ui2-clean 既有环境，pii 收集缺
error_types 稀疏环境（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
