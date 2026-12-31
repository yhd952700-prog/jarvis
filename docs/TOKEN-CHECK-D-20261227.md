# TOKEN-CHECK-D 20261227 令牌核查续批 d

范围：本地证明令牌生命周期（`src/gateway/local_proof.py`
issue/validate/claim/redeem/release/consume/request_token）+
SecureRandom 令牌尺寸。token-check-b（JWT/bearer/配对）、
c（邀请链接）、credential/oauth/key 已覆盖面未重做。
探针先实证，守卫先红 6 后绿 6。判定扩唯一权威
`src/common/token_value.py`（proof scope/token、bound pid、
finite expiry、mint bytes）。

## 真缺陷与修复

1. **垃圾 raw 崩校验面**：容器/bytes/None 进 `_digest`
   AttributeError，release/consume 同崩。现判定拒绝，
   校验/占用/核销读 False、释放/消费 no-op。
2. **垃圾 scope 照签照验**：`scope='banana'` 签发后以同名
   scope 校验通过，容器 scope 照存。现只认 any/handoff/reset，
   签发 ValueError、未知请求 scope 永不匹配。
3. **bound_pid 垃圾崩/冒充**：容器/str 校验时 TypeError，
   `True` 读 pid 1 照验。现签发只认真正整数，
   存量垃圾读哨兵永不存活。
4. **篡改条目不死/崩**：NaN expiry 永不过期照验，
   str expiry 崩，claimed 垃圾含糊。现有限过期判定，
   篡改条目校验时清除 fail-closed。
5. **令牌表无界**：3000 次签发全留。现封顶 512，
   淘汰最旧未占用，全占用拒绝签发。
6. **请求头 repr 骑行**：list 头 str() 成 `"['a', 'b']"`
   当令牌。现只认文本、判定后回。
7. **弱令牌照铸**：`SecureRandom.token_hex(0)=''`,
   `token_hex(True)` 1 字节，巨尺寸内存杠杆。现
   16..1024 真整数判定（>=128 位），垃圾 ValueError。

## 验证

守卫 `tests/test_token_check_d_20261227.py` 先红 6 后绿 6；
回归 token b/c + security_compliance + broker + ttl
155 passed、5 红为既有环境（stash 前后同红，
ModuleNotFound 等，`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）。
如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机管道/真桌面壳交接。
