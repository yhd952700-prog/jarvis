# NOTIFY-CHECK 20261226 通知核查

范围：通知中心（a2a push/list/ack/delete/ack-all + inbox 通知
行 + 员工通知偏好读面）与 Web Push（总开关/订阅登记注销/
发送负载）。提醒排程、审批/告警推送文案缩短（TS 判定）、
托盘气泡（tray-check）已查未重做。

## 已查一致（未重做）
- 通知只四类（done/stuck/needs_decision/budget）、损坏状态
  文件严格读拒绝读写不装未读 0、无主通知只归 root、ack-all
  只确认自己的、偏好关掉的事件 suppressed 不记不推。
- Web Push 默认关、只发归属账号 fail-closed、endpoint
  SSRF 白名单+发送前复校验+不跟随重定向、404/410 清失效
  订阅、VAPID 私钥 0600 不进响应。

## 真缺陷与修复
新唯一权威 `src/common/notify_value.py`（文本安全仍归
draft_value，本模块加通知封顶与规范形状读）：
1. 通知写面 str() 化无界：list 标题落 repr、换行标题骑行、
   空标题、十万字正文、list owner 变无人认领的 repr 身份、
   未知 event 原样落盘。现标题单行非空 ≤500、正文多行
   ≤5000、owner/bot_id 单行 ≤200，非法拒绝记录；未知
   event 读作 kind 事件不落盘。NoticeBody 同封顶。存量
   通知封顶 1000（已确认最旧先走）。
2. 已读真值读：存量 acked="false" 被读成已读藏起通知，
   acked=1 同样。现只有规范 True 已读，其余读未确认；
   list 对外形状坏类型读空（容器不再原样送出），inbox
   read/标题/正文/发送人同口径。
3. id str() 匹配：id=None 的存量通知 ack "None" 能确认、
   重复 id 删除一次删全部（含他人同 id，端点归属只看
   第一条）。现 id 规范判定精确匹配，删除只删第一条，
   端点归属与删除同口径。
4. Web Push 开关 bool() 读：存量 enabled="false" 把推送
   打开，写面 "false" 同样落盘成开。现只有规范 True 开，
   status/vapid/订阅门同口径；订阅库形状坏（非列表/非
   dict 行）读空不崩计数与发送。
5. 订阅键 str() 化：keys 非 dict 崩 AttributeError、list
   键落 repr、带空格假键、超短 auth、list/空账号全接受，
   每账号订阅无界。现账号判定、键 base64url 尺寸带判定
   （p256dh 80–128、auth 16–64）拒绝，注销 strip 与登记
   同口径，每账号上限 20 台。
6. 发送负载原样骑行：list 标题照发、外部 url 成通知点击
   目标（钓鱼面）、超大 tag。现标题/正文判定垃圾拒绝
   发送（invalid_payload），url 只收同源路径、tag ≤128，
   垃圾 extras 丢弃不带出。
7. 通知偏好读面非 dict 配置崩（上游 except 放行掩盖）：
   现形状判定读默认全开，只有规范 False 关。

## 验证
守卫 tests/test_notify_check_20261226.py 先红 6 后绿 7；
回归见 journal（--noconftest 主机高载如实标注，终态以
CI 为准）；flake8 改动文件净。

## 登记残留
- 订阅库文件损坏仍按空库读、随后 save 覆盖（与通知面
  严格读口径不同；改严格读须产品口径，另批）。
- 存量重复 id/坏行不回写清洗（读面已防误认/误藏）。
- 失效订阅清理按 endpoint 跨账号删（endpoint 本为浏览器
  唯一，410 即全失效，口径未动）。
- 未验：真浏览器订阅/真推送服务、CI 终态、常驻旧树未含。
