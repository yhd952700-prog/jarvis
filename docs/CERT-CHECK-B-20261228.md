# CERT-CHECK-B 2026-12-28

证书残留核查续批 b。判定仍归唯一权威 `src/common/cert_value.py`，
不另立副本；cert 首批已判定面未重做。探针只临时目录先实证全中。

## 真缺陷与修复
1. 端口/Content-Length 尾随换行照收（`$` 锚点）+ 前导零影子拼写：
   现 fullmatch 规范十进制。
2. 后端主机 TEST-NET/文档/benchmark/保留段 `is_private` 误判照转发：
   现显式本地网段（回环/RFC1918/link-local/ULA），IPv4-mapped 解包同判。
3. 代理路径 `%2e%2e` 穿越、编码控制字符、`#fragment` 照转发：现拒绝。
4. headers 重复 Authorization 双骑、冒号/bidi 名、bidi 值照转发：
   现 token 名、异值重复整组丢弃、同值去重、Cf/Co 值拒绝。
5. RSA-1024/EC-192/CA:TRUE 百年证书照服务、过期证书探活上下文照建、
   cert/key 尾随垃圾照骑：现强密钥（RSA>=2048/EC P-256+/Ed25519+）、
   弱签名 MD5/SHA1 拒绝、有效期跨度封顶、leaf CA 拒绝、PEM-only
   文件、探活钉证书同判有效期/强度。
6. `SSL_CERT_FILE` 垃圾 CA 未捕获崩/静默回落：新 `judged_ca_context`
   唯一判定，oauth/runtime 两消费方 fail-closed 中性拒绝。

## 验证
守卫 `tests/test_cert_check_b_20261228.py` 先红 6 后绿 6；窄回归
cert b+首批+gen_local_cert 16 passed（`--noconftest` 高载标注，
终态以 CI 为准）；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：弱密钥/CA leaf/超长有效期本地证书今后拒绝服务，须重生成；
`SSL_CERT_FILE` 指向垃圾/缺失文件今后中性拒绝而非回落系统信任。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真手机信任。
