# PUSH-CHECK 20261227 推送核查续批

范围：待批推送负载/深链/归属账号、提醒推送三通道
（Console/Windows/Multi/WebPush）残留面。20261226
push-check 与 notify 已判定面不重做，探针先实证。

## 真缺陷与修复
判定扩唯一权威 `src/common/notify_value.py`
（`push_field_text`/`approval_id_or_none`/`push_sent_count`/
`push_reason_or_empty`），不建第二权威：
1. 待批负载容器 id 被 str() 成 repr 进深链/tag、超长 id
   撑爆 tag/url、非 dict 记录与 evil property 崩负载面、
   容器标题崩 shorten。现全判定，垃圾 id 读空、深链回
   根路径，字段垃圾读空。
2. 待批归属账号容器 str() 化。现 push_account 判定，
   垃圾 fail-closed 不广播。
3. 提醒 WebPush 通道 sent="false" 崩比较、sent=True 假
   成功、非 dict 结果崩、异常原文骑行、容器账号照传。
   现 sent 只认真 int、结果须 dict、异常只留类型名、
   账号判定。
4. Multi 通道 evil channel 崩、非 list 结果崩、异常原文
   骑行。现 channel 判定、结果形状判定、只留类型名。
5. Console 通道容器标题/正文/幂等键原样落盘+横幅 repr。
   现判定，垃圾拒绝不落盘；Windows 气泡同判定去 str()。

## 验证
守卫 tests/test_push_check_20261227.py 先红 3 后绿 4；
回归 push/notify 守卫 23 passed，1 红为稀疏树缺 sidecar
既有（stash 对照同红）；reminders/webpush 红为稀疏树
既有环境（stash 对照）；ruff F,E9 净。--noconftest
高载标注，终态以 CI 为准。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真浏览器订阅/真推送、Windows 真机。
