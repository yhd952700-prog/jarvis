# CalDAV 核查续批 b（2026-12-27）

范围：CalDAV 残留 exact/secret/无界形状；calendar 首批/b/c/d/e
已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/calendar_value.py`（主机分类/数字主机委托
`discovery_value`）。

真缺陷与修复：
1. 远程/LAN http 明文送密码：网关 sync 路径接受
   http://example.com，工具门却要求 https 除本机，两门不一致
   弱门可达。现 http 只认 loopback（127.1/2130706433/
   0x7f000001/sub.localhost 等全拼写委托 discovery 主机权威），
   https 不变（含 LAN https）。
2. 数字垃圾主机 999.999.999.999 / 1.2.3.4.5 / 4294967296
   当 DNS 名照过。现 discovery 新增 numeric_host_ok 唯一判定
   （inet_aton 真地址才过，零地址只认零拼写）。
3. 同步无总界：100 日历 × 10000 事件、巨文本先 encode 后查界、
   假 import 计数 10**9 进结果、上游迭代异常原文回吐。现全同步
   处理封 COMPONENT_MAX、巨数据编码前拒、计数 exact 有界判定、
   client/principal/迭代异常中性 ValueError、store exact 类型。
4. 凭据形状：username 变体选择符影子拼写、控制/孤 surrogate
   密码照连；工具门 isinstance/urlparse 跑 evil 子类钩子且只认
   三种 loopback 拼写。现 username identity 判定、密码拒 Cc/Cs、
   工具门委托 caldav_url_or_none 同一判定。

验证：守卫 tests/test_caldav_check_b_20261227.py 先红 6 后绿
6 passed；窄回归 calendar b/c/d/e + discovery-d +
tools-connect-b + 本批 43 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 CalDAV
服务/账号。LAN http 自建服务按既有工具口径拒绝，https 可用。
