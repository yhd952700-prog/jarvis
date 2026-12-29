# CALENDAR-CHECK 2026-12-27

范围：本机日历残留形状面（store 入参/存量行/账号集/提醒窗、
.ics/CalDAV 入口、网关 CalDAV 错误回吐）。前批 uid upsert/
全天/空白倒置、写闸、UTC 窗口排序未重做，探针先实证。

真缺陷：裸串 account_ids 逐字拆（"ab" 拆成两账号）、容器账号
元素/标题/地点/账号/id sqlite 绑定崩、标题无界照收、date
start 崩、get/delete 容器 id 崩、due 垃圾分钟崩/负数/天文
溢出、list 垃圾窗口崩、一坏存量行（坏 start）毒化整表、
import 容器 data/source 崩、CalDAV 异常原文（含连接信息）
回吐网关 502、容器 account_id 经 str() 进 IPC 信封。

修复：新唯一权威 src/common/calendar_value.py（有界文本/
账号集裸串一个 principal 垃圾丢弃 fail-closed/datetime-or-date/
due 分钟钳 [1,1440]/路径判定）；store 全字段写前判定中性
ValueError 不回吐，存量坏行跳过、坏 end 读 None 不回写不删，
import 一坏行跳过不毒化整批，网关 CalDAV 502 不回吐原文。

验证：守卫先红 6 后绿 6；回归 calendar 全套 25 passed
2 skipped（icalendar 未装，--noconftest 高载标注，终态 CI）；
ruff F,E9 净。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
icalendar 在场导入、真 CalDAV 服务。存量坏行不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮，本线未删）。

## 续批 b（calendar-check-b）

范围：双引擎 calendar.store 适配层 envelope/build/unwrap/
client/sidecar/judge 残留面；首批 store 面、TS 判定核心未
重做，探针先实证。

真缺陷：容器 space `str()` repr（含 secret）进 IPC 信封、
十万字 space 照收、unhashable method 崩、未知 method 原样
回吐、裸串 params 崩、secret 键 params 原样进请求、非映射
response/error 崩 unwrap、容器 error name/message repr 回吐、
拒绝 params secret 骑行、transport/sidecar 异常原文（含
secret）回吐、垃圾信封触达 sidecar、非映射 outcome 崩、
judge 裸 `dict()` 崩。

修复：判定扩唯一权威 `src/common/calendar_value.py`
（`judged_calendar_space/method/params`、`calendar_error_parts`，
委托 `failure_value` 不另立副本；space 为有界账号文本）。
垃圾信封读 `global_legacy`，垃圾 build Space 仍
`MissingSpaceError`；全判定 fail-closed 中性报错，secret 键
丢弃，真 typed facts 与真 TS 拒绝保活，垃圾零触达 sidecar。

验证：守卫先红 6 后绿 6；回归 calendar 全套+本批守卫
36 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

未验：CI 终态、全量 conftest、常驻旧树、真 sidecar 判定、
Windows 真机、真 CalDAV。存量坏行不回写不删（Hughes 已批
删，须备份+清单+CI 绿轮，本线未删）。

## 续批 c（calendar-check-c）

范围：调用方 verdict 回填对账 + 网关账号集 + CalDAV/
.ics 入口残留面；首批 store 形状、续批 b 双引擎信封、
TS 判定核心未重做，探针只临时目录、假 judge 先实证。

真缺陷：bogus validate verdict 照过（空标题/倒置入库）、
fake empty 藏自己日程、upsert bogus IndexError、
insert_new 造重复行、extra_count=999 扩删、import_row
bogus 崩 dtstart、raise source 容器 repr 回吐 secret；
evil str/datetime 子类钩子崩且 secret 外抛；重复 id
原始 IntegrityError；账号集无界 IN 占位、dict 拆键；
网关 subtree 裸串逐字拆、is_root="false" 读根可见旧
数据；.ics 无界读；CalDAV file: scheme/凭据 URL/垃圾
store 照连。

修复：判定扩唯一权威 `src/common/calendar_value.py`
（`judged_calendar_verdict` exact 键集+staged facts 精确
对账、exact 文本/datetime/路径、账号集封顶 1000、
`caldav_url_or_none` 只认 http/https 无凭据）；store
verdict 中性拒绝零写入、重复 id 中性 ValueError、.ics
5MB/10000 条封顶；网关账号集判定 fail-closed。TS 核心
仍是判定权威，对账只拒自相矛盾 verdict。

验证：守卫先红 7 后绿 7；窄回归 calendar 全套+网关
43 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真 CalDAV/真账号。存量坏行不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删）。

## 续批 d（2026-12-27）

范围：日历残留 exact/secret/bidi/无界形状；首批 store
入参/存量行、续批 b 双引擎信封、续批 c verdict 回填
不重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/calendar_value.py`（secret 形委托
`redaction.contains_secret`）。

真缺陷：secret 形/bidi/代理字符标题账号照进 store 并
回吐；CalDAV 坏端口/百分号编码主机/fragment secret
照过；evil int/tzinfo 子类钩子崩回吐；账号集垃圾洪泛
无界扫描；坏账号存量行读成根旧数据、倒置存量 end
照留、secret 标题行照读；evil CalendarEvent 子类
property 钩子崩回吐；due 窗口 9999 年溢出崩；.ics
代理字符文本原始 UnicodeEncodeError、组件无界逐个
过判定门、垃圾 dtstart 崩整批；CalDAV 日历/事件无界、
一坏事件中止整轮同步；list 无界物化。

修复：文本判定拒 Cc/Cf/Cs 与 secret 形；CalDAV 书面
端口/百分号主机/fragment 判定；due 只认 exact int；
tzinfo 判定转 plain UTC、钩子异常读 None；账号扫描
封顶；坏账号行跳过不读根、倒置 end 读 None；事件
exact 类型+实例字典字段；due 窗口钳制；.ics 编码
中性拒绝、组件封顶、dt 判定跳坏行；CalDAV 封顶
逐事件跳坏；list 扫描封顶。

验证：守卫先红 6 后绿 6；窄回归 calendar 全套 36
passed + ledger 13 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；tests 零删除。

未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 CalDAV/真账号。存量坏行读面清洗/跳过不
回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删）。

## 续批 e（2026-12-27）

范围：日历残留 exact/secret/无界/隐形/一致性形状；
首批/b/c/d 已判定面未重做，探针只临时目录先实证。

真缺陷：Zl/Zp 行段分隔、CGJ、tag 字符拆影子拼写照进
标题/账号，合法 ZWNJ/ZWJ 人名与家庭 emoji 反被拒；
NFD/NFC 与 human: 拼写把同一账号拆影子，保留
role:/principal:/__unassigned__ 账号照存；垃圾 max_len
崩比较、天文 cap 扩宽；Windows 别名存储路径
（CON.json/ADS 冒号/尾点）照过；CalDAV 空格主机/路径、
空标签、连字符边缘标签照连；verdict staged facts
evil-eq phase/outcome 钩子造分支、secret 形 stage 回吐、
天文 count 照对账。

修复：判定仍归唯一权威 `src/common/calendar_value.py`；
文本 NFC 折叠、隐形判定（身份面另拒变体选择符，正文
emoji 保留）；账号委托 principal 唯一权威（空串旧根
保留）；cap exact 有界判定；路径每段委托 path 唯一
权威别名判定（盘符段保留）；CalDAV 主机标签形状判定
（IP 字面量/单标签 LAN 保留）；verdict facts exact
类型、stage 判定标签、count 有界。

验证：守卫 `tests/test_calendar_check_e_20261227.py`
先红 6 后绿 6；窄回归 calendar b/c/d/e 25 passed
（`--noconftest` 高载标注，终态以 CI 为准）；其余
calendar 套件 23 红为稀疏树缺 sidecar，stash 基线
同红已核；ruff F,E9 净；tests 零删除。

未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 CalDAV/真账号。存量坏行读面清洗/跳过不
回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删）。

## 续批 f（2026-12-28）

探针实证真缺陷：包围标记/私用区/未分配字形与行首
组合标记照骑标题/ID，NBSP/全角空格拆影子标题；
分隔符拆分 secret（s.k-/sk_-/ghp/.）照进标题；
事件 ID/UID 命名空间/保留占位/Windows 别名/百分号
编码/穿越/冒号影子/混合同形照作第二身份，导入
upsert 不收敛；存量 UID 读面未走 identity 判定，
与写面不一致。

修复：判定仍归唯一权威 `src/common/calendar_value.py`；
文本拒 Me/Co/Cn 与包围标记范围、行首组合标记，Zs
变体规范为普通空格，身份面 NFKC 折叠；拆分 secret
委托 auth 唯一权威；`event_id_or_none` 拒命名空间/
保留（委托 principal）、Windows 茎与混合同形（委托
path）、编码/穿越/冒号影子，合法 UID 形状
（abc@google.com、urn:uuid:...、café/中文）保留；
新增 `uid_or_none`，store 存量读与写同判。

验证：守卫 `tests/test_calendar_check_f_20261228.py`
先红 4 后绿 4；窄回归 calendar b/c/d/e/f + caldav b
35 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 CalDAV/真账号。存量坏行读面清洗/跳过不
回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删）。部署注意：影子字形标题、拆分 secret、
命名空间/别名/编码 ID 今后拒绝，存量此类行读面
跳过/UID 读空。

## 续批 g（20261228）

真缺陷：`STATUS:CANCELLED` 导入成活事件、取消更新
不删既有行；`DURATION` 被丢弃（PT2H/-PT1H/P36500D
全 end=None）；存量行 start 在日历边缘带偏移
（9999-12-31T23:00-14:00）UTC 转换溢出崩整表；
事件 ID 边缘标点/空段/点段/空格/边缘 @
（.alice、a//b、a/./b、a..b、alice@）第二身份；
CalDAV 下划线主机与编码/点穿越、空段路径照收。

修复：判定归唯一权威 `src/common/calendar_value.py`
新增 `cancelled_status`/`duration_or_none`；取消事件
不导入、已知 UID 取消删同账号既有行；判定 DURATION
（非负、封顶 3660 天）设 end，垃圾时长跳行；
存量溢出行跳过不崩；ID 须首尾字母数字、无双点/
空格/多 @/空段点段；CalDAV 主机标签拒下划线、
路径拒编码穿越与空段。合法 UID/CalDAV 形状保留。

验证：守卫 `tests/test_calendar_check_g_20261228.py`
先红 5 后绿 5；窄回归 calendar 首批/b/c/d/e/f/g
40 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 CalDAV/真账号、RRULE 重复展开（仍只导入
首个 occurrence）。存量坏行读面跳过不回写不删。
部署注意：取消事件今后删同账号同 UID 行，边缘 ID
与下划线主机 CalDAV 今后拒绝。

## 续批 h（20261228）

真缺陷：填充字形（Hangul/Braille/半角 filler、对象
替换）标题照存成全隐形事件；编码/Unicode 连字符
secret（%73k-、sk&#45;、sk‐）照进标题；实体/注入
分隔事件 ID（alice&ampbob、alice;bob、alice|bob）
第二身份；影子 STATUS（全角/entity cancelled）
导入成活事件；账号集 10000 垃圾/重复行藏真账号
读空；空 id add 存不可见删不掉的行；CalDAV URL
query 凭据（?password=/?token=）照连。

修复：判定仍归唯一权威 `src/common/calendar_value.py`
（filler 委托 path、解码委托 protocol、命名实体
委托 grant，不另立副本）；文本拒 filler 与编码/
连字符 secret，合法 fish & chips/100% coverage/
café 保留；ID 拒实体与 ;|?#,<> 分隔；cancelled
NFKC+解码折叠同判并删既有；账号集扫 100000
收集至帽 1000；add 空 id 生成 id；CalDAV 拒
query。合法 UID/CalDAV 形状保留。

验证：守卫 `tests/test_calendar_check_h_20261228.py`
先红 6 后绿 6；窄回归 calendar 首批/b/c/d/e/f/g/h
46 passed（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净；tests 零删除。

未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 CalDAV/真账号、RRULE 重复展开与
RECURRENCE-ID/SEQUENCE 同步语义（仍只导入首个
occurrence、例外覆盖主行、旧 SEQUENCE 可覆盖）。
存量坏行读面跳过不回写不删。部署注意：filler/
编码 secret 标题、实体注入 ID、影子取消、带
query 的 CalDAV URL 今后拒绝，空 id add 今后
生成 id。
