# NOTIFY-CHECK-B 20261227 通知核查续批

范围：双引擎 notify-shorten 适配层（envelope/build/unwrap/
client/sidecar/judge）+ tasks/notify_text verdict 回填。
notify/push 20261226 已判定面、goal_notify 已判定面、TS
判定核心未重做，探针先实证。

## 真缺陷与修复
判定扩唯一权威 `src/common/notify_value.py`（委托
failure_value，不另立副本）：
1. 容器 space repr（含 secret）进 IPC 信封、十万字 space
   照收。现只认有界单 token，垃圾信封读 global_legacy，
   垃圾 build Space 仍 MissingSpaceError。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃，classes/limit typed 事实保活。
3. 非映射 response/error 崩 unwrap，容器 error name/message
   repr 回吐。现中性判定，真 TS 拒绝仍 typed 带 reason。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   零触达 sidecar，malformed fail-closed。
5. shorten_text 容器文本 repr 进通知、verdict units 越界/
   负/bool/str 崩或误读、ellipsis="false" 真值加省略号、
   未知 error 静默。现文本有界判定（None 读空），units
   只认 -1/范围内真 int 且有界，未知 error 拒绝，只有
   规范 True 加省略号。

## 验证
守卫 tests/test_notify_check_20261227.py 先红 6 后绿 6；
回归 notify/push/dual-shorten 20 passed / 2 红为稀疏树缺
sidecar/ 既有环境（stash 对照同红，--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机、真推送。

## 续批 c（影子/隐形/一致性残留）
notify 20261226/20261227、endpoint/push 已判定面未重做。
判定仍归唯一权威 `src/common/notify_value.py`（影子折叠
委托 `principal_names.shadow_fold_text`，secret 判定委托
`session_value.secret_shaped_text`）。
1. 影子身份分裂：全角/NFD/NBSP 是第二 notice id/owner/
   bot/push kind-item/approval id/payload tag，ack/delete/
   belongs 原样比较致影子存量通知不可见不可确认。现
   NFKC+Zs 折叠一身份、三处按判定身份比较；混排同形、
   填充字、纯标点、保留拼写（role:/principal:/human:
   含全角影子、global_legacy/__unassigned__）拒绝，纯
   非拉丁名与 ★ 保留。垃圾字符串 owner 归谁都不（非
   字符串/空白仍无主旧口径只归 root）。
2. 分隔拆分 secret（sk- <token>/sk-|<token>/s.k.-<token>）
   与非字符/填充/Zl/Zp 照骑标题/正文/对外文本/shorten/
   payload。现精确+分隔压紧拼写同判、隐形字节拒绝
   （ZWNJ/ZWJ、符号后 emoji 变体选择符保留）；标题
   NFC+Zs 折叠、纯标点拒绝。
3. payload 点击 URL：百分号编码 secret/反斜杠、.. 段、
   全角影子路径照过。现解码拼写同判，垃圾 URL 丢弃。
4. VAPID subject 全角 mailto 读成邮箱本体、混排同形
   邮箱照签。现须 ASCII 规范拼写；push reason 影子
   拼写读真值、纯标点读空。
5. 前缀遮蔽：10000 行垃圾订阅/最新 1000 条垃圾通知
   遮住真实行。现订阅只计候选形行（总扫描有界
   100000），通知列表取最新 1000 条归属者。
验证：守卫 tests/test_notify_check_b_20261227.py 先红 5
后绿 6 passed；窄回归 notify/push/endpoint/dual 50
passed（--noconftest 高载标注，终态 CI；vapid 两红为
缺 py_vapid/pywebpush 环境面）；ruff F,E9 净；tests
零删除。存量坏行不回写不删；未验 CI 终态/全量
conftest/常驻旧树/Windows/真推送。
