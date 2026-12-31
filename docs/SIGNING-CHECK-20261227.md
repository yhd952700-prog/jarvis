# SIGNING-CHECK 2026-12-27

签名残留面核查：发布清单签名工具（sign_release_manifest）与本地
HTTPS 自签证书（gen_local_cert）。installer_signing、esign、
upgrade 签名本体已判定面未重做。探针只临时目录先实证全中。
判定唯一权威新增 `src/common/signing_value.py`（严格 JSON 委托
atomic_value、secret 形态委托 redaction）。

## 真缺陷与修复

1. **防重放水位线可降级**：已有 sequence=10 时显式 `--sequence 1`
   或同值照签；重复 JSON 键（99 后跟 1）last-wins 重置；垃圾已有
   序号重置为 1。现严格 JSON（重复键/NaN/4MiB 有界）+ 序号必须
   严格大于已有，垃圾已有序号拒绝不重置。
2. **artifact 穿越/绝对路径照签**：`../outside.zip` 与绝对路径都签，
   与客户端 resolve_artifact 拒绝目录外不一致；目录内符号链接指向
   外部照签。现只认发布目录内相对路径，链接拒绝。
3. **secret 字段骑行签名清单**：`api_key` 等额外字段与垃圾
   generated_at 原样进清单并被 manifest_signature 背书分发。
   现 secret 形键/值全深度拒绝，generated_at 形状判定。
4. **export 毁私钥**：`export-public-key --out <私钥文件>` 把公钥
   写到私钥上毁掉私钥；fmt 垃圾静默读 base64。现同路径拒绝、
   fmt 只认 pem/base64。
5. **keygen 暴露/误覆写**：`--force` 覆盖 0644 占位文件保留 0644；
   `force="false"` 真值覆写；key_dir 是文件裸崩 FileExistsError；
   私钥符号链接/无界读。现 exact bool、落盘后 chmod 0600、
   中性 SigningError、链接/过大拒绝。
6. **versions 裸串逐字拆**：`versions="0.2.0"` 拆成 ./0/2。
   现只认字符串列表。
7. **本地证书 SAN/days 垃圾**：days=0/100000/True 照发；
   `*`、`*.example.com`、公网名/IP、坏名照进 SAN——手机信任后
   可冒充公网站点。现 days 1..3650 exact int，SAN 只认
   localhost/本地后缀名/私有·回环·CGNAT 地址，LAN 探测同判定
   过滤公网地址。
8. **证书路径覆写**：cert==key 时私钥覆写证书；key 符号链接跟随
   覆写目标；非原子直写。现同路径/链接拒绝，atomic_write 落盘，
   双亲目录创建，私钥 0600。
9. **自签证书无约束扩展**：只有 SAN。现补 BasicConstraints
   CA:FALSE（critical）、KeyUsage、EKU serverAuth、SKI，
   not_valid_before 回退一天容时钟偏差。

## 验证

守卫先红 6 后绿 6；窄回归守卫+signing e2e+gen_local_cert+
manifest-trust 20 passed / 6 红为稀疏树缺 Go 引擎二进制既有环境
（stash 基线同红，`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机/DPAPI/真证书签名、真账号。
