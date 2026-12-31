# BROKER-CHECK-B 2026-12-28

经纪核查续批 b：broker 残留新形状。broker 首批 20261226、
shell/host/interface/actor 已判定面不重做。探针只临时目录先实证。
24 家嘲讽按 Hughes 令常开到变态真狠；本批还账点：影子凭据键
照骑审计、拆分 secret 进 stdout、影子 granted id 照过。

## 真缺陷与修复（唯一权威 src/common/broker_value.py）

敏感键判定委托 redaction 凭据词表、拆分 secret 委托 grant
权威、身份形状委托 principal/session 权威；本地弱敏感表删除。

1. **影子/同义凭据键照骑**：apiKey、带空格 access_token、
   authorization、cookie、csrf_token、全角 token 照进执行结果
   审计。现委托 redaction 判定全剥，monkey 等良性键保留。
2. **拆分/编码 secret 正文**：stdout 明文 secret、stderr 逗号
   拆分、百分编码拼写照骑。现 redact_text 脱敏 + 拆分/解码
   副本同判整段掩码，bidi/控制符剥离。
3. **无界/巨数/evil 钩子**：50000 键照骑、10**400 巨 int、
   -0.0、evil dict/str 子类钩子崩清洗器、影子 EXIT_CODE 与
   exit_code 双份、非零退出读 ok。现 exact 类型、扫描封顶
   10000 收集判定 256、巨 int 读 None、-0.0 归一、影子重复
   键丢弃、非零退出 ok/success 读 False。
4. **影子 granted/request id**：../abc、%61bc、(abc)、
   alice:ads.txt、全角、secret 形 id 照过，evil __eq__ 与
   evil approval_id 属性崩。现 canonical id 判定（形状委托
   principal/session），非规范拼写拒绝不折叠到他人 grant，
   属性崩读 None。
5. **政策裁决残留**：secret/bidi reason、secret correlation
   id、影子 approval id、evil 子类裁决照被执行。现 exact
   类型 + reason secret/bidi 拒绝 + id canonical 判定。

## 验证

守卫先红 5 后绿 5（tests/test_broker_check_b_20261228.py）；
窄回归 broker 首批/b + broker-vault + exit + interface +
actor-b 38 passed、shell 首批 + approval-k 8 passed
（--noconftest 高载标注，终态以 CI 为准；capability 首批
4 红为 expiry-g 窗口判定与旧夹具时间的基线不一致，非本批
文件、无 broker 引用）；ruff F,E9 净；tests 零删除。
稀疏树须含 sidecar，否则 TS duration 判定不可用、审批
默认 TTL 构造崩（基线假象，非本批）。

## 残留

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；
CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号未验。
部署注意：影子/同义凭据键与 secret 正文今后不入审计，
非规范 granted id 今后拒绝、须 exact 账本 id。
