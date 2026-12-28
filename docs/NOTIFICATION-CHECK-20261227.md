# NOTIFICATION-CHECK 20261227 通知核查续批

范围：通知残留 exact/secret/无界形状——notify_value 本体、
a2a 通知对外/归属/状态文件、notify_text limit facts。
notify 首批（通知中心/WebPush）、notify-check-b（双引擎
shorten）、push-check（approval/reminder）已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/notify_value.py`（secret 形委托
redaction.contains_secret，严格 JSON 委托 atomic_value）。

## 真缺陷与修复
1. evil 子类钩子造 secret：str strip/replace 把标题/正文/
   owner/id/identity/订阅键/vapid/shorten 文本读成 secret
   形照收，dict get 造 payload，list 谎报长度造 units，
   int 比较钩子让负 sent count 过关。现全 exact 类型，
   钩子永不跑，units 回 plain list 副本。
2. secret 形骑行：secret 形标题/正文/owner/id/tag/url
   fragment/shorten 文本/reason/approval id 照进通知与
   推送。现判定拒绝（url/tag 丢弃，通知本身保留）。
3. 无界：百万空格 strip 扫描成短标题、存量 outward 文本
   十万字/bidi 照送、sent count 天文。现 raw 封顶先行，
   outward exact 有界且拒 bidi/控制/代理/secret。
4. a2a 对外整 dict 拷贝：篡改行 api_key/extra 原样送出。
   现白名单字段；归属判定 exact owner/is_root，evil eq
   不能冒充本人；kind/event exact，report_* 容器文案拒绝
   不再 repr 进通知。
5. 通知状态文件重复键 last-wins 换 notifications、NaN
   照载、无界整读、符号链接跟随。现有界严格 JSON 拒绝，
   链接拒绝，记录表 exact 封顶；list 扫描封顶、排序键
   exact，ack/delete 存量 id exact 匹配。
6. notify_text limit facts evil int/float 钩子造事实文本。
   现委托 notify_value.shorten_limit_facts exact 判定。

## 验证
守卫 tests/test_notification_check_20261227.py 先红 6 后
绿 6；窄回归守卫+notify 两批+push 两批+e6 31 passed /
1 红为稀疏树缺 sidecar，补检出后单跑绿（--noconftest
高载标注，终态以 CI 为准）；ruff F,E9 见 journal。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真推送/真账号。
