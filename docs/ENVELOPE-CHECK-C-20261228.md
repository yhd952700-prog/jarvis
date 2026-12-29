# ENVELOPE-CHECK-C 2026-12-28

信封残留新形状；envelope 首批/b、protocol a–f 已判定面未重做，
探针只临时目录先实证全中。判定归唯一权威
`src/common/audit_value.py` 新增 `judged_envelope_fields` /
`_plain_copy_or_none`（解码键身份委托 protocol 权威、影子折叠
委托 principal），verdict/aggregate/playlist 信封委托之，
sync 信封在 `sync_value.envelope_parts`。24 家嘲讽按 Hughes 令
常开到变态真狠，本批还账点：编码 error 照骑 ok 旁被丢弃、
结果活别名、evil 键钩子、同步信封第二载荷。

真缺陷与修复：

1. **编码 error 隐藏拒绝**：`%65rror`/`&#101;rror`/`\u0065rror`
   旁 `ok:True` 此前读未知键丢弃，成功藏拒绝；未知键第二载荷、
   缺 ok/result 读空成功、`ok:"true"` aggregate 照骑。现编码
   拼写与未知键拒绝，ok 须真布尔，ok 须带 result、非 ok 须带
   error；影子拼写（全角）仍读真字段。
2. **结果活别名**：verdict/aggregate/playlist result、error、
   outcome 此前是调用方同一对象，判定后改即改已接受信封。现
   有界 exact-JSON 副本（节点/深度/字符串帽，evil 子类与
   NaN/inf 拒绝，-0.0 归一）。
3. **playlist evil 键钩子**：`set(value)` 与 hash 碰撞的
   `dict.get` 跑 evil str 子类 eq。现确切键集先验（exact str
   键），钩子永不跑。
4. **sync 信封第二载荷**：未知/影子/编码字段照骑 `{v,pub,ct}`
   旁，垃圾非 base64 ct 照过形状判定。现确切三键、ct 须
   base64 判定（委托 crdt_b64_ok）、version 须 exact int。

验证：守卫 `tests/test_envelope_check_c_20261228.py` 先红 4
后绿 4；窄回归 envelope a/b/c + aggregate-c + verdict/aggregate
双引擎 + audio-e 35 passed（--noconftest 高载标注，终态以 CI
为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：编码/未知信封字段、缺
result/error、非 JSON 结果、非 base64 ct 今后拒绝。未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、真
sidecar/同步对端账号。
