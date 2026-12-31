# PUSH-CHECK 20261226 推送核查

范围：Web Push 发送/订阅/VAPID/SW 脚本/网关写面、告警与
待批推送台账（push_ledger）。notify-check 已覆盖面（总开关
真值、订阅键判定、负载 url/tag、偏好形状）不重做。

## 已查一致（未重做）
- 默认关、只发归属账号 fail-closed、endpoint SSRF 白名单+
  发送前复校验+不跟随重定向、404/410 清失效、VAPID 私钥
  0600、台账跨进程认领防双发、核心不可用不烧去重名额。

## 真缺陷与修复
判定仍归唯一权威 `src/common/notify_value.py`（新增
`vapid_subject_or_none` / `push_identity_or_none`），不建
第二权威：
1. VAPID sub 原样骑行：env 配 `mailto:`（空地址）、带空格/
   换行、https 带 userinfo 全被签进 JWT。现严格判定，垃圾
   回默认占位并告警；裸邮箱补 mailto: 不变。
2. VAPID 私钥损坏崩面：损坏文件让 status/vapid-key 直接
   崩、RSA 密钥在 assert 处崩；两进程首启 O_TRUNC 互相
   覆盖生成两把公钥分叉。现损坏/非 EC P-256 明说
   ValueError，status 浮现 `vapid_error` 不崩、vapid-key
   回 409；创建改 O_EXCL 独占，输家读赢家密钥。
3. 发送存量坏行崩整批：订阅行缺 endpoint 时 KeyError 在
   try 外，整批推送崩；同 endpoint 重复行双发；poster
   返回 True/字符串状态被当结果判定。现坏行只计本条
   失败、重复行只发一次、状态只认真 int。
4. 账号形状：list_subscriptions/push_status 原样比账号
   （带空格查不到、list 账号计数口径不一）；无效注销仍
   读改写订阅库，损坏库被空库覆盖。现账号同走判定，
   无效/无删除的注销是 no-op 不落盘。
5. 台账 entries 非 dict（存量坏形状）进认领/记账面崩；
   kind/item_id/account list 被 str() 化成 repr 身份、
   payload 缺 title 在发送面崩后仍记账——一生只尝试
   一次的名额被垃圾输入烧掉。现 entries 形状事实如实
   上报 TS 判定后换空 dict；身份/负载在烧名额之前判定
   拒绝，合法重试仍可发出。
6. 网关写面：enabled 普通 bool 接受字符串强制转换；
   keys dict 无界。现 StrictBool、keys ≤8 项且值 ≤256。
7. 推送 SW 脚本信任负载：非字符串 title/body/tag 原样
   进通知、外部 url 成点击打开目标。现字符串+封顶判定，
   url 只收同源路径，其余回根路径。

## 验证
守卫 tests/test_push_check_20261226.py 先红 7 后绿 7；
回归见 journal（--noconftest 主机高载如实标注，终态以
CI 为准）；flake8 改动文件净。

## 登记残留
- 订阅库文件损坏仍按空库读、随后 save 覆盖（notify-check
  登记残留，改严格读须产品口径）；本批只堵无效注销的
  无谓覆盖。
- 台账 entries 一生只尝试一次、无到期清理（既有口径，
  清理会复活已推送事件，未动）。
- 存量重复订阅行不回写清洗（发送面已去重）。
- 未验：真浏览器订阅/真推送服务、CI 终态、常驻旧树未含。
