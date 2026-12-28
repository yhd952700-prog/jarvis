# PUSH-CHECK-B 20261227 推送核查续批 b

范围：订阅库落盘/登记/对外/计数、失效清理、网关 owner 门、
VAPID 私钥文件残留面。push-check 首批/续批（待批深链/tag、
提醒 WebPush sent、Multi、Console 落盘）、notify/notification
已判定面不重做，探针只临时目录先实证全中。判定扩唯一权威
`src/common/notify_value.py`，严格 JSON 委托 `atomic_value`。

## 真缺陷与修复
1. **订阅库翻转/跟随/无界**：重复键 `enabled:false→true`
   后者胜打开推送、NaN 照载、符号链接库跟随、20000 行整段
   载入。现 1MiB 有界严格 JSON（重复键/NaN 整库拒绝读关）、
   O_NOFOLLOW 不跟随链接、行扫描封顶；dict 坏行保留逐条计
   失败，存量不擅删。
2. **evil 钩子造订阅**：evil dict `get`/evil str `strip` 造
   endpoint+keys 照登记，evil endpoint 照过校验。现全 exact
   类型，钩子永不跑。
3. **假键照登记**：长度带判定收解码非 65 字节 p256dh、12
   字节 auth，永发不出的假订阅占位。现解码形状判定
   （p256dh 65 字节、auth 16 字节）。
4. **失效清理跨账号**：同 endpoint 两账号，alice 收到 410
   连带删 bob 行。现只删本账号失效行；evil-int poster 状态
   `__eq__` 恒真读已送达，现 exact int。
5. **对外骑行/假计数**：`list_subscriptions` 原样回额外
   `api_key` 字段，status 数重复/垃圾行。现白名单判定副本
   （去重），计数只数判定行。
6. **owner 门假值**：`is_owner="false"` 真值过全局开关门、
   `viewed_as_by=0` 读本人、principal 不判定。现 exact True、
   viewed 须 None、principal 判定。
7. **私钥链接改权限**：`vapid_private.pem` 符号链接目标被
   chmod 0600 并当私钥读、巨文件整段载入。现 lstat 拒链接/
   非普通文件、16KiB 有界 O_NOFOLLOW 读；订阅库保存 chmod
   同口径。backend env 垃圾值不再原样进日志。

## 验证
守卫 `tests/test_push_check_b_20261227.py` 先红 5 后绿 5；
窄回归守卫+push 两批+notify 两批+notification **34 passed /
1 红**为稀疏树缺 sidecar 既有（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真浏览器订阅/真推送。
