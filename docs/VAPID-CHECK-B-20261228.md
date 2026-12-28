# VAPID 核查续批 b（2026-12-28）

范围：VAPID 残留新形状；首批（aud/明文/auth/host/b64/目录符号链接/
poster 形状）、push a–d、endpoint a–c、notify 已判定面未重做，探针
只临时目录先实证全中。判定归唯一权威 `src/common/notify_value.py`，
py-vapid/pywebpush 仍是签名/加密权威，不另立副本。24 家嘲讽按
Hughes 令一直开到他们嘲我们变态真狠，本批还账点：令牌可发往错误
推送服务、秘密头照发、影子 sub 照签。

## 真缺陷与修复

1. **poster Authorization 未判定**：给 FCM 签的 JWT 重放到 Mozilla、
   垃圾 `vapid t=garbage`、Bearer 密钥、过期/超 24h exp、secret sub、
   alg=none、假 k 全部照发。现 `vapid_authorization_or_none` 判定：
   只认 `vapid t=<ES256 JWT>, k=<P-256 点>`，aud 必须等于本端点
   judged origin，exp 在 RFC 8292 24h 窗内，sub 为 judged subject，
   header 恰 {typ:JWT, alg:ES256}，签名 64 字节，k 为曲线上点。
   签名验证仍归推送服务；`_vapid_authorization` 输出先自判定。
2. **poster 头只有形状**：秘密额外头（X-Api-Key）、TTL 负数/巨数/
   非数字/前导零、Content-Encoding identity、Content-Type 垃圾、
   secret Topic、垃圾 Urgency 照发。现只认发送路径自设六头并逐头
   判定语义（TTL 0..2419200、Urgency 枚举、Topic token ≤32 非
   secret、编码 aes128gcm、类型 octet-stream），头名规范化。
3. **sub 影子拼写**：`MAILTO:` 被再加前缀成 `mailto:MAILTO:...`，
   mailto query、IP 字面量域、坏标签域（-b.com/a..b）照签；https
   sub 可指 localhost./[::1]/下划线/单标签主机。现 scheme/主机
   大小写与尾点折叠为一规范形，邮箱本地/域标签逐段判定，https
   主机须公网点分域名。
4. **push 目录是文件崩**：`vapid_public_key` 抛 FileExistsError 而非
   调用方统一处理的 ValueError。现目录非目录/mkdir 失败一律中性
   ValueError（vapid-key/status 面读 409/如实错误）。
5. **私钥文件多块 PEM**：尾随垃圾与第二把密钥块被静默忽略，盘上
   文件与实际在用密钥不一致。现只认恰一块 PRIVATE KEY PEM。
6. **b64url 第二拼写**：空白/填充变体与规范形同字节。现只认规范
   无填充 base64url（judged auth 本就是此形）。

## 验证

守卫 `tests/test_vapid_check_b_20261228.py` 先红 6 后绿 6；窄回归
push-d 6 passed、endpoint-c+notify-b 12 passed、vapid 首批可跑子集
2 passed（其余需 py_vapid/pywebpush，本机 tools venv 缺，终态以 CI
为准；首批 poster 垃圾 auth 夹具配套改真签名，断言不降）；
`--noconftest` 高载标注；ruff F,E9 净；tests 零删除。

## 残留/部署注意

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删
数据）。今后 poster 只发本端点 aud 的 VAPID 令牌与六个判定头；
畸形 sub 回落占位；多块 PEM 私钥拒绝须清理为单块。如实未验：CI
终态、全量 conftest、常驻旧树、Windows 真机、真订阅/真推送、
py-vapid 真签名输出形状（自判定按 RFC 8292 形状，CI 覆盖）。
