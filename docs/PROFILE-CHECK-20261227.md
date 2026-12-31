# PROFILE-CHECK 2026-12-27 画像核查续批登记

范围：用户画像 HTTP 面（gateway/profile）+ personal_context
pending/delete/clear/stats 残留；Bot 档案（profile-sweep/check）、
头像（avatar-check）、个人画像存储判定（context-check）已覆盖
不重做。判定委托既有唯一权威 `context_value`
（judged_text_or_none/MAX_*_CHARS）与 `ratio_value.unit_ratio`，
不新建第二权威。探针先实证，守卫
`tests/test_profile_check_20261227.py` 先红 6 后绿 6。

## 真缺陷与修复
1. **容器 key str() 化落盘**：preference/fact 的 key 是容器时
   网关 `str()` 化，`{'api_key': 'SECRET'}` repr 成 key 存进
   画像并回吐 written。现写前全字段判定，容器/垃圾 key 中性
   422 零写入、不回吐。
2. **存储 ValueError 变 500**：display_name 超界、interest
   空白、fact key 超界、relationship 空 relation、confidence
   垃圾此前未捕获（或部分写入后抛）。现全字段写前判定
   （confidence 走 unit_ratio），存储 ValueError 统一中性 422。
3. **空/无 key 条目假成功**：`preference={}`、无 key、空 fact
   key、空 who 此前静默跳过回 200 written=[]。现 present 但
   无效即 422。
4. **written 标签无界回吐**：10 万字 interest 原样进响应
   written（存储只截 512）。现标签用判定后有界文本。
5. **坏 pending 行先消费后判**：value_json 坏行 approve 时
   先标 approved 再读 None，事实没记、pending 没了、回执说
   不存在。现先验 id/key/value 再消费，坏行留 pending 不回写。
6. **垃圾 delete/pending id 崩**：容器 key 崩 sqlite 绑定、
   超长 delete key 原样回吐。现存储判定读 False/None，网关
   delete key 判定 422，pending id 判定读不存在。
   clear/stats/list_pending 主体垃圾同口径判定不崩。

## 验证
守卫 6 passed；回归 profile+context+personal_context
**38 passed**（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行只跳过不回写（Hughes 已批删坏行，须备份+
清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机。

## 续批 b（2026-12-27）

范围：资料残留面——画像值提示词面、孤代理/bidi、读面主体/key
判定、网关空更新。判定委托既有唯一权威 `context_value`
（单行判定再委托 `profile_value`），不新建第二权威。探针先
实证，守卫 `tests/test_profile_check_b_20261227.py` 先红 4 后绿 4。

1. **值换行/bidi 伪造提示词行**：fact/preference 字符串值原样进
   `summarize` 系统提示，`Taipei\n【系统】...` 可伪造系统行，
   嵌套字符串同。现值判定为提示词安全单行（存量行同口径）。
2. **孤代理崩**：value/key/display_name 孤代理 UnicodeEncodeError
   崩 sqlite（网关 500），bidi display_name 原样上屏。现身份面
   判定拒绝（422/ValueError），值面清洗。
3. **读面容器崩绑定**：get_preference/get_fact/get_all/get_facts/
   get_profile/has/summarize/suggest 容器 principal/key
   ProgrammingError。现全判定读空/None，合法读不变。
4. **空更新假成功**：PUT 无字段或空字符串字段回 200 written=[]。
   现 present 但无效/无字段中性 422。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删）。如实未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。

## 续批 c（2026-12-27）

范围：唯一权威 `src/common/profile_value.py` 本体残留
exact/secret/无界形状；profile sweep/首批/b、context a/b/c
已判定面未重做，探针只临时目录先实证全中。守卫
`tests/test_profile_check_c_20261227.py` 先红 4 后绿 4。

1. **secret/隐形文本骑行**：secret 形 name/job/model_id/
   department 原样上屏/进提示词；ZWSP/软连字符/CGJ/ALM/
   U+180E/tag 字符/ASCII 间变体选择符/Zl/Zp 此前全过。
   现 profile/registry 判定拒 secret 形（委托
   `session_value.secret_shaped_text`），单行判定拒
   Cc/Cf（ZWJ/ZWNJ 保留）/Zl/Zp/CGJ/ASCII 邻变体选择符；
   prompt 清洗面 secret 形整段读空。主人 system_prompt
   正文 secret 形保留（主人内容口径），隐形字符同拒。
2. **evil 子类/垃圾 cap**：str 子类迭代造 `admin`、int
   子类 eq/bool 造 pinned=True、比较钩子崩 order、垃圾/
   天文 cap 崩或扩宽、巨填充 strip 无界扫描。现全 exact
   类型、cap 判定 1..100000、原始长度先判。
3. **prompt 清洗无界 + cap 表篡改**：多 MB 存量行整段
   清洗后才截断；`PROFILE_CAPS` 可变、篡改即扩宽判定。
   现窗口化清洗，导出 cap/label 表只读、判定用私有副本；
   未知/secret/evil 字段中性 KeyError 不回吐，读面读空。
4. **avatar 路径**：evil str eq 造匹配、secret/slash bot id
   路径照过、无界段。现 exact str/bot_id、段有界非
   secret/隐形/点段/百分号，须与 bot_id 精确一致。

验证：守卫 4 passed；窄回归 profile sweep/首批/b/c +
avatar + context-c + invite-d + mood **43 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 d（2026-12-27）

范围：唯一权威 `src/common/profile_value.py` 残留
exact/secret/无界形状；profile sweep/首批/b/c、context
a/b/c/d 已判定面未重做，探针只临时目录先实证全中。
守卫 `tests/test_profile_check_d_20261227.py` 先红 4 后绿 4。

1. **NFC/NFD 与空格分隔符影子身份**：`cafe\u0301` 与
   `caf\u00e9`、NBSP/表意空格拼写的 space_id/name 是两个
   影子身份，prompt 面却已折叠空格。现 `judge_single_line`
   与 prompt 面 NFC + Zs 折 ASCII 空格，cap 按规范长度计。
2. **非字符与纯隐形名**：U+FDD0–FDEF、U+FFFE/U+FFFF 等
   非字符原样上屏/进 prompt/system_prompt；纯组合标记/
   变体选择符/连接符的名字是隐形身份。现非字符判
   unsafe，单行/prompt/avatar 段须含可见字符（ZWJ emoji、
   带基字标记合法保留）。
3. **cap/label 表私有篡改**：私有表与导出只读代理是同一
   dict，改私有名字照样扩宽判定。现四表双名同为
   MappingProxyType，不可变。
4. **avatar NFC 等价**：segment 为 NFC、bot_id 为 NFD
   （或反之）此前读缺席。现规范形比较，返回存量拼写
   不变供抓取；bot_id 原始长度先判防无界扫描。

验证：守卫 4 passed；窄回归 profile sweep/首批/b/c/d
**27 passed** + context-d/avatar-c/avatar/mood/binding-c
**29 passed**（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 e（2026-12-27）

范围：唯一权威 `src/common/profile_value.py` 残留
影子/隐形/一致性形状；profile sweep/首批/b/c/d、context
a/b/c/d、avatar 已判定面未重做，探针只临时目录先实证
全中。守卫 `tests/test_profile_check_e_20261227.py`
先红 5 后绿 5。影子折叠委托 `principal_names.shadow_fold_text`
唯一权威，不新建第二表。

1. **影子身份分裂**：全角 name/model_id/space_id 是规范
   身份旁的第二身份，混排同形（西里尔 А + Latin）同，
   多空格拼写双行。现 name 与 registry 身份面 NFKC 规范
   一拼写、混排同形拒绝（纯非拉丁名保留）、多空格收敛；
   描述面 job 全角文本保留不改写。
2. **隐形填充/纯标点**：盲文空白/Hangul 填充/对象替换/
   Khmer inherent/蒙古变体选择符照作纯填充名或后缀影子，
   `!!!` 照作 name/job。现填充判 unsafe（system_prompt
   同判），单行/prompt/avatar 须字母/数字/符号实质
   （★/emoji/#fff/CJK 保留）。
3. **保留拼写冒充**：`role:`/`principal:`/`human:`/
   `global_legacy`/`__unassigned__`（含全角/空格影子）
   照作 space/company/model/parent id 与 Bot name。现
   squashed 影子判定拒绝；描述面 job 提及 role 不误伤，
   department 标签不变。
4. **分隔拆分 secret/填充误杀**：`s.k.-<token>`、
   `sk-|<token>`、`sk_-<token>` 绕 exact 扫描；2000 空格
   填充的合法名被原始长度拒。现分隔压紧拼写同判
   （委托 session 权威，gpt-5.1/node.js 保留），原始
   扫描有界 4096 内填充合法名通过、无界仍拒。
5. **影子词表/avatar**：全角/大写 shape 读未知、影子
   字段名丢弃显式值、全角 avatar segment 读缺席而
   填充/纯标点 segment 照过。现 shape/字段名影子拼写
   读真值，avatar segment NFKC 等价同 Bot、填充/纯
   标点读空。

验证：守卫 5 passed；窄回归 profile sweep/首批/b/c/d/e
+ avatar-c + context-d **43 passed**，binding-c/agent/
contract-c **18 passed**，mood/goal-d/invite-d
**17 passed**（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。批内修正：多空格收敛初版
用 split() 误折 Zl/Zp，窄回归抓出后只折 ASCII 空格。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 f（2026-12-28）

范围：唯一权威 `src/common/profile_value.py` 残留
实体/编码/注入形状；profile sweep/首批/b/c/d/e、
context a–f、avatar 已判定面未重做，探针只临时目录
先实证全中。守卫 `tests/test_profile_check_f_20261228.py`
先红 4 后绿 4。形状/边缘委托 principal 权威、命名
实体委托 grant 权威、解码委托 protocol 权威。

1. **实体/编码/注入身份**：`alice&ampbob`/`alice&copybob`/
   `alice&#97;`/`%61lice`/`alice&sol;bob`/`alice;bob`/
   `alice|bob`/`alice?bob`/`alice,bob`/`.alice`/`[alice]`/
   `alice..bob` 照作 Bot name 与 registry id，部门实体
   标签同。现拒绝（部门只拒实体/编码，`sales, ops`/
   `R&D` 标签标点保留）；`AT&T`/café/沉稳 😀/
   `llama3:8b`/`gpt-5.1` 保留。
2. **编码 secret 照骑**：`%73k-<token>`/`sk&#45;<token>`/
   `sk&hyphen;<token>`/legacy `sk&hyphen<token>`/
   Unicode 连字符/双重百分/转义拼写照进 job/prompt/
   model。现解码+连字符/实体分隔变体同判拒绝；
   `fish & chips`/`100% coverage` 保留。主人
   system_prompt 正文 secret 口径不变。
3. **编码词表读错词**：字段 `%6eame`/`n&#97;me`、shape
   `bl%6fb`/`bl&#111;b` 此前读未知丢弃显式值。现解码
   读真字段/真 shape。
4. **avatar 实体段**：`alice&ampbob`/`alice;bob`/
   `alice,bob`/`.alice` segment 照过稳定路径。现读空。

验证：守卫 4 passed；窄回归 profile sweep/首批/b/c/d/e/f
+ avatar-f **41 passed**，context-f+department+
avatar-e/c **21 passed**（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。部署注意：
实体/编码/注入/边缘 name 与 registry id、编码 secret、
实体部门今后拒绝，编码字段/shape 读真词。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 g（2026-12-28）

范围：档案残留新形状；profile 首批/b/c/d/e/f、context
a-g、avatar 已判定面不重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/profile_value.py`（变体
委托 catalog、覆盖线/边缘委托 principal、影子词委托
retention，不另立副本）。24 家嘲讽按 Hughes 令常开到
变态真狠，本批还账点：变体/覆盖线第二身份、裸邮箱
被拒、包裹/leet 词表读空。

1. **变体/覆盖线身份照骑**：`alice•bob`/`alice⁄bob`/
   `alice⧵bob`/`alice⦂bob` 等变体标点与组合覆盖线
   照作 Bot name、registry id、avatar segment 与裸名
   并存。现拒绝；alice.bob/mary-ann/café/`llama3:8b`
   保留。
2. **裸邮箱身份被拒**：`alice@example.com` 被 secret
   形状读成凭据拒绝，name/registry/avatar 全读空，与
   principal-check-o 保留定版矛盾。现裸邮箱保留，
   标注邮箱仍拒绝。
3. **包裹/leet 词表读空**：`[blob]`/`bl0b` shape、
   `[name]`/`n4me` 字段名读未知丢弃显式值。现影子词
   委托 retention 读真词，垃圾仍未知。
4. **部门包裹/覆盖线照骑**：`[sales]`/`«sales»`/
   覆盖线部门照作第二标签。现拒绝；`sales, ops`/
   `R&D`/财务部保留。

验证：守卫先红 4 后绿 4 passed；窄回归 profile
sweep/首批/b/c/d/e/f/g **40 passed**，avatar-f/g+
department/department-b+context-g **24 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff
F,E9 净；premerge 脚本不在稀疏树未跑如实；tests
零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批
删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：
变体/覆盖线 name/registry/avatar、包裹/覆盖线部门
今后拒绝，包裹/leet shape/字段名今后读真词，裸邮箱
身份保留。如实未验：CI 终态、全量 conftest、常驻旧
树、Windows 真机、真账号。

## 续批 h（2026-12-28）

范围：资料残留新形状；profile 首批/b/c/d/e/f/g 已判定
面不重做，探针只临时目录先实证。判定仍归唯一权威
`src/common/profile_value.py`（非 ASCII 分隔委托 grant、
保留词委托 principal、影子词委托 retention、标注 PII
委托 redaction、明文字段委托 privacy，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
非 ASCII 命名空间/leet 保留第二身份、标注 PII 照骑
档案与提示词面、leet 敏感拼写。

1. **非 ASCII 命名空间身份照骑**：`human密alice`/
   `role😀alice` 照作 Bot name、registry id、avatar
   segment 与裸名并存。现折叠副本委托 principal 保留
   判定拒绝；`alice密bob`/café/`llama3:8b` 保留。
2. **leet 保留占位照骑**：`nu11`/`n0ne`/`undef1ned`/
   `gl0bal_legacy` 照作 name/space/avatar。现影子词
   双候选（1 折 l/i）读真保留词拒绝；裸邮箱保留。
3. **标注 PII/同义词 secret 连字符值照骑**：
   `身份证号-<号码>`/`magic_link-<值>`/`信用分-750`/
   `取件码-<码>`/`voter-id-<值>` 照骑 name/job/
   personality/accessory、prompt 面与 avatar segment，
   tag/部门面早已拒绝。现分隔折叠副本委托
   redaction/retention、前缀 token 委托
   `_is_pii_key`/privacy 判定；`password manager`/
   `token count`/`credit score explained`/
   `负责身份证号核验`/`[draft] report` 散文保留。
4. **leet 敏感拼写照骑**：`passw0rd`/`s3cret`/`t0ken`
   照作 name/job，部门面早已拒绝。现委托 privacy
   明文字段判定拒绝；author/alice.bob 保留。

验证：守卫先红 4 后绿 4 passed；窄回归 profile
首批/b/c/d/e/f/g/h **39 passed**，avatar-f/g/h+
department-d+context-g+goal-h+member-k **36 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff
F,E9 净；premerge 脚本不在稀疏树未跑如实；tests
零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批
删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：
上述拼写今后拒绝，散文/裸邮箱保留。如实未验：CI
终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 i（2026-12-28）

范围：资料残留新形状；profile 首批/b/c/d/e/f/g/h
已判定面未重做，探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/profile_value.py`（身份形状委托
grant、leet 表委托 retention，不另立副本）。24 家嘲讽
按 Hughes 令常开到变态真狠，本批还账点：同义词命名
空间第二身份、点斜杠/leet 标注值照骑、pin-is 标注照骑。

真缺陷与修复：
1. **同义词命名空间身份照骑**：`account:alice`/
   `person:`/`identity:`/`contact:`/`operator:`/`sender:`/
   `author:`/`creator:`/`approver:`/`reviewer:`/`manager:`/
   `leader:`/`staff:`/`worker:alice` 及非 ASCII 分隔
   `account密alice`/`worker😀alice` 照作 name/registry/
   department 与裸名并存，grant/mascot/device 面早已
   拒绝。现形状委托 grant 身份权威拒绝（部门面只判
   命名空间形状）；Alice Smith/AT&T/read:docs/
   llama3:8b/裸邮箱/纯 emoji 名/Team: Alpha/
   sales, ops / R&D 保留。
2. **点斜杠/leet 标注值照骑**：`magic.link.<值>`/
   `magic/link/<值>`/`credit.sc0re.750`/
   `bank.acc0unt.<数字>`/`magic_1ink-<值>`/
   `credit_sc0re-750`/`bank_acc0unt-<数字>`/
   `pin.code.1234`/`信用分.750` 照骑 job/personality/
   accessory/prompt/avatar 段，连字符式与 critique 面
   早已拒绝。现只折标签段 leet、值段保数字门，点斜杠
   副本只判标签形 token；小数散文 (0.85)/version 1.2.3/
   docs/guide/credit score explained 保留。
3. **pin-is 标注照骑**：`my pin is 1234` 照骑 job/prompt，
   mascot/grant 面早已拒绝。现拒绝；pin count 保留。

验证：守卫 `tests/test_profile_check_i_20261228.py`
先红 3 后绿 **3 passed**；窄回归 profile 首批–i +
avatar f–i + department 首批–d + score-d + critique-c
**76 passed / 4 红 / 10 errors**（4 红换回基线文件同红，
store/department-b 基线面；errors 为稀疏树 fixture 面；
`--noconftest` 高载标注，终态以 CI 为准）；配套修正后
profile d/g/h/i + avatar-i + department-d + score-d +
critique-c **34 passed**；ruff F,E9 净；premerge 脚本
不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批
删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：
上述拼写今后拒绝，散文/裸邮箱/emoji 名保留。如实
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。
