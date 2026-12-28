# DEVICE-CHECK-D 20261228

设备残留面续批 d。首批/b/c 已判定面不重做；探针只临时目录
假值先实证全中。判定仍归唯一权威 `src/common/device_value.py`
与 `src/common/pairing_value.py`，保留/别名/弱密钥/敏感键/
split-secret 判定委托 principal/path/token/auth 权威，不另立副本。
24 家对手嘲讽按 Hughes 令一直开到他们嘲我们变态真狠；本批还账点：
设备身份还能有第二拼写、relay 弱密钥照样认证。

## 真缺陷与修复
1. 设备 id 保留/别名/纯标点：`null`/`global_legacy`/
   `__unassigned__`/`COM1`/`LPT9`/`----` 照作 device_id 与真设备
   并存，relay 面早已拒绝。现拒绝；`dev-1234`/`console`/
   `auxiliary`/`mary-ann` 保留。
2. 身份面命名空间/影子：`agent:alice`/`human/alice`/`null`/
   `CON`/`con.txt`/`alice.`/`a/b`/`../alice`、PUA/未分配/包围
   字形、分隔拆分 secret 照骑 id 列表/绑定/LAN principal；
   `alice`/`ALICE`/全角三份并存。现 principal 权威判定、
   影子折叠去重保首形；café/中文/空格名保留。
3. 文本面影子/split-secret：entity/pair_code/secret_hash/
   公开设备 name/source/reason 照骑 PUA 与 `s.k-<token>`；
   snapshot URL 收 `javascript:`。现拒绝，URL 只收 http(s)。
4. 审计面：敏感同义词 pwd/cvv/authorization/signature/csrf
   照骑、影子重复键后写覆盖先写、-0.0 与 1e308 照骑。
   现 auth 权威敏感判定、影子键首写胜、float 封顶 1e12、
   -0.0 归一（expires/trust 同）。
5. relay 弱密钥：重复/周期/弱词/PUA 拼写满足长度照样认证。
   现 token_urlsafe 字符集 + token 权威弱判定，弱值轮换。

## 验证
守卫 `tests/test_device_check_d_20261228.py` 先红 5 后绿 5；
窄回归 device a/b/c/d 23 passed（`--noconftest` 高载标注，
终态以 CI 为准）；pairing 两批 13 passed/1 红，红为稀疏树缺
sidecar 基线（stash 抽查同红；抽查时共享 stash 栈竞态误 pop
avatar 线 stash 入本树，mascot/profile 改动原样保留未碰、
未入本批提交，stash 对象 e19b8aae 可恢复，本线改动按脚本重放
复跑绿）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：保留/别名设备 id、命名空间身份、
弱 relay 密钥今后拒绝/轮换。未验：CI 终态、全量 conftest、
常驻旧树、真设备 relay、Windows 真机、真账号。
