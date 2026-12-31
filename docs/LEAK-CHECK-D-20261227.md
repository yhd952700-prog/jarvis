# LEAK-CHECK-D 2026-12-27

范围：泄漏残留 exact/secret/无界形状；leak 首批/b/c、redaction 首批/b/c/d、scan/pii 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/redaction.py`（脱敏+自检，REDACTION_VERSION 19→20，升版触发旧日志重扫）+ `src/common/leak_scan.py`（导出闸独立规则）。

## 真缺陷与修复

1. **未知 Authorization 方案残留**：SSWS/JWT/HOBA/Mutual/自定义方案通用规则只吃方案词，令牌原样落盘；vapid/Signature 参数串（t=/signature= 在尾部）同漏，三面全漏。现未知方案首词像凭据（含数字/符号或 key=value 参数串）整行遮；`Authorization: required for access`、`Basic understanding` 不误伤。
2. **URL 路径/查询键**：Alchemy/Infura/QuickNode/Ankr/Blast/Chainstack/GetBlock/NodeReal/BlockPI/Tenderly/Thirdweb/Moralis RPC 路径键、Loggly inputs UUID、Sentry DSN 公钥（userinfo 无口令，邮箱规则误吃且导出闸漏判）、drpc `dkey=` 此前三面全漏。现主机形路径段判定；无键的 RPC 端点不误伤。
3. **连接串/特殊标签**：Azure `SharedAccessKey=`（AccountKey 已判、SharedAccessKeyName 不误吃）、WireGuard `PresharedKey`、GCP `private_key_id`、kubeconfig `client-key-data`、LDIF `userPassword::`、Redis `requirepass`、ldapsearch `-w`、`X-Session`/`x-honeycomb-team` 头、Vault `Unseal Key N:` 此前三面全漏；`OKX_PASSPHRASE=` 脱敏已遮但自检词界挡环境前缀、导出闸无 passphrase 标签，两面漏判，`passphrase=configured` 自检反误报。现三面同判，良性状态词不误伤。
4. **口令哈希/密钥材料**：pwdump LM:NT、MySQL `*40hex`、Postgres `md5<32hex>`、htpasswd apr1/{SHA}、Juniper `$9$`、Fortinet `password ENC`、Cisco type7（只遮 `7` 残留哈希）、minisign/signify secret key、SSH2 私钥块此前三面全漏。现整段遮；CA 指纹 `sha256:<hex>` 不误伤。
5. **集群/厂商令牌**：Docker Swarm `SWMTKN-1-`、kubeadm bootstrap `--token abcdef.<16>`、k3s `K10<64hex>::server:`、Rancher `token-xxxxx:`、OpenShift `sha256~`、NuGet `oy2`、crates.io `cio`、RubyGems `rubygems`、Terraform Cloud `atlasv1.`、Pulumi `pul-`、Okta 裸 `00<40>`、WorkOS 非 hex `sk_`、Stytch `secret-test-`、Dynamic `dyn_` 三面同补（前缀 distinctive 才纳入）；`token-abc12:short` 不误伤。

## 验证

守卫 `tests/test_leak_check_d_20261227.py` 先红 6 后绿 6 passed；窄回归守卫+leak 首批/b/c+redaction 首批/b/c/d **42 passed**（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；裸 64hex 私钥/无前缀厂商令牌形态歧义未纳入；etcd/zookeeper/netscaler 等命令形口令未纳入（形态歧义）。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
