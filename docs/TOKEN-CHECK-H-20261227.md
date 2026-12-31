# TOKEN-CHECK-H 20261227 令牌核查续批 h

范围：`src/common/token_value.py` 唯一权威本体残留
exact/secret/无界形状。token-check-b（JWT/bearer/配对）、
c（邀请）、d（本地证明）、e（ops 令牌报告）、f
（search-tokens）、jwt-check、bearer-check、auth-check-c
已判定面未重做。探针只临时目录先实证，守卫先红 5 后绿 5。

## 真缺陷与修复

1. **巨 int 崩数值判定**：ttl/leeway/attempts/finite-expiry
   填 `10**400` 时 `float()` OverflowError 裸崩；attempts
   maximum、shared-secret min_chars、optional-label cap、
   revocation now 垃圾同崩。现范围先判、界 exact 有界、
   垃圾 fail-closed 不崩；shared secret 最低 16 不可被
   min_chars=0 降掉。subject/token/hash/proof 原始长度
   先判，巨空白填充不照收。
2. **异常回吐 secret/巨串**：algorithm 判定把呈现值原样
   拼进 ValueError（secret 形、十万字照进日志）；claim
   name 同。现中性报错不回吐。HS 密钥 surrogate 裸崩
   UnicodeEncodeError、算法 `HS512 `（尾空格）绕过
   64 字节下限、unhashable 算法 TypeError。现算法只认
   规范 HS256/HS512、密钥有界、surrogate 读 ValueError。
3. **params secret 值骑行/evil 钩子**：良性键下 secret 形
   值（嵌套同）原样进 IPC；evil dict `items()`、evil str
   键 `lower()` 绕 secret 键判定、evil int 子类、巨 int
   （json/repr 崩）、bidi 值照收；codes evil/巨 int 照收。
   现 exact dict/键/标量、secret/bidi 值整键丢弃、int
   封 1e18、节点预算、codes exact 有界；total_tokens
   事实保留。
4. **metadata 浅拷贝别名/bidi/巨串扫描**：metadata_or_raise
   返回浅拷贝，事后改嵌套输入即改已判定 metadata（可塞
   secret）；bidi 值照进签名载荷；巨串先 secret 扫描后
   判长（20k 单 token 扫描 8 秒级）。现返回判定深快照、
   bidi/surrogate 拒绝、长度先判再扫描。
5. **JWT 签名段字符集未判**：签名段 `!!!secret!!!` 照过
   严格段判定。现三段全 base64url 字符集。

## 验证

守卫 `tests/test_token_check_h_20261227.py` 先红 5 后绿
**5 passed**；窄回归守卫+token b/c/d/e/f+jwt+bearer+
dual ops/search **48 passed / 2 红**为 tools venv 缺
`regex` 既有环境（f 批同红记录），clickup/figma/auth-c
**20 passed**（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
