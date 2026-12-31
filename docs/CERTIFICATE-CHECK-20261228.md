# CERTIFICATE-CHECK 2026-12-28

证书残留新形状；cert 首批/b 已判定面未重做。判定仍归唯一权威
`src/common/cert_value.py`，不另立副本。24 家嘲讽按 Hughes 令一直开到
他们嘲我们变态真狠，本批还账点：过期/弱密钥 CA 包照信任、编码斜杠
穿越、代码签名证书当 TLS 叶、无关证书塞链。

## 真缺陷与修复（探针只临时目录先实证全中）

1. **CA 包未判定**：`judged_ca_context` 只查 PEM 形状，过期 CA、
   RSA-1024 CA、200 份重复叶照建信任上下文（OpenSSL 忽略信任锚
   过期）。现逐张解析判定：有效期窗口、强密钥、弱签名拒绝、重复
   DER 拒绝、封顶 1024 张、寿命封顶 40 年（根证书几十年，不用叶
   的 10 年帽）；自签叶 pin 仍允许（cert-check-b 合同）。
2. **编码斜杠穿越**：`/%2e%2e%2fetc`、`/..%2fetc`、`/..;/etc`、
   `/....//etc`、双编码 `%252e%252e%252f` 照骑代理路径。现任意编码
   深度拒绝 `%2f`/`%5c`，`;params` 点段与纯点段拒绝。
3. **叶用途未判定**：EKU 仅 codeSigning、无 SAN（CN-only 浏览器
   拒）、KeyUsage 无握手用途的证书照服务。现 SAN 必须有 DNS/IP，
   EKU 在场须含 serverAuth，KeyUsage 在场须允许
   digitalSignature/keyEncipherment/keyAgreement。
4. **链塞无关证书**：叶后跟无关叶、重复叶照骑。现非叶链证书须
   CA:TRUE，重复 DER 拒绝。
5. **zone id / C1 控制**：`fe80::1%eth0` 照作后端/监听主机，转发
   头值 C1 控制（`\x85`）与首尾填充照骑。现拒绝。

## 验证

守卫 `tests/test_certificate_check_20261228.py` 先红 4 后绿 4；
窄回归 cert 首批/b + 本批 15 passed / 1 稀疏基线红（稀疏树缺
`scripts/start_jarvis.py`，`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留 / 部署注意

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删
数据）。部署注意：含过期/弱密钥/重复证书的 `SSL_CERT_FILE` 包今后
中性拒绝须清理；无 SAN / EKU 非 serverAuth 的本地证书今后拒绝须
重生成（gen_local_cert 生成的带 SAN+serverAuth 不受影响）；编码斜杠
路径今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真手机信任/真账号。
