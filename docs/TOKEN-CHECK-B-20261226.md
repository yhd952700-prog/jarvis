# 令牌核查续 2026-12-26

范围：JWT 签发/校验/刷新/吊销/内省、bearer 头提取、配对码
存量行、同步配对令牌、设备 token_jtis。接续 token-check
（被执行风险拦下未做）。已查安全未重做：API Key 判定
（key-check）、过期判定 TS 核（expiry）、账号 epoch/停用
预检、离席锁、配对码哈希/单次使用/TTL 本体。

## 核查结论（真缺陷，探针实证）

- bearer 提取接受内嵌空格/换行的令牌与十万字头；签发接受
  空/list 主体、裸字符串 roles/permissions（下游子串判定）、
  list metadata、十万字 claims；存量/签名载荷同类垃圾原样
  读回，缺 jti 还现场发明 UUID 绕过吊销。
- exp leeway 方向反了：用 now+leeway 判过期，令牌在真正
  过期前 30 秒就被拒；handler 配置垃圾（algorithm
  none/HS999、TTL 字符串/bool、leeway 字符串/巨值、密钥组合
  不匹配、key_file 缺失）迟崩或签 1 秒令牌。
- 内省把已过期、已吊销 refresh 令牌报 active；无期望类型
  的 validate_token 只查 access 吊销，refresh 吊销被绕过。
- 吊销行 NaN/垃圾 expires_at 崩或静默不生效，list jti
  str() 化、垃圾 kind 永不命中、list subject 绑参崩；
  revoke_token 不验签，伪造令牌可吊销受害者 jti 并污染
  吊销表；create_token_pair 回报配置 TTL 而非钳制后实际
  TTL；subject JTI 索引无界增长。
- 配对码存量非 dict 行 / attempts 垃圾崩 claim，主体垃圾
  行 KeyError；同步配对 verify 把 list 令牌 str() 化、
  存量哈希裸字符串逐字比；设备 token_jtis 存量垃圾崩
  记录/撤销。

## 修复

新唯一形状权威 `src/common/token_value.py`（过期判定仍归
expiry TS 核、验签仍归 PyJWT，不建第二判定）：主体/jti/
claims/metadata/bearer/算法/TTL/leeway/吊销 kind 与到期/
配对 attempts/哈希形状逐项判定。写面垃圾 ValueError，
存量/签名面清洗 fail-closed（裸字符串 permissions 读
[]）；leeway 改 now-leeway；内省只报真有效；任一 kind
吊销即杀令牌；revoke_token 先验签；pair 回报实际 TTL；
subject 索引剪过期并封顶；呈现令牌封顶 16384（校验面判定，不改 openapi 模型面）。

## 验证

新测先红 7 后绿 7；回归 jwt-kernel + revocation +
revoke-all + token-header + 本批 66 passed 1 skipped
（--noconftest 主机高载如实标注，终态以 CI 为准）。

## 残留

存量坏行不回写清洗（读面已 fail-closed，删数据待 Hughes
批）；HS 短密钥长度未强制（存量测试/部署口径，env 占位
密钥已拒）；双 ApiKeyManager 合并仍是替换批（key-check
登记）。如实未验：CI 终态、全量 conftest、常驻旧树未含
修复、真模型/真设备配对。
