# 终端核查 2026-12-26

范围：终端本体判定——owner shell 闸（`gate.py`）、风险分级
（`risk.py`）、本地执行（`local.py`/`config.py`）、子进程环境
（`env_policy.py`）、per-Space 工作目录（`workspace.py`）、
进程登记（`process_registry.py`）、作用域/生命周期
（`scope.py`/`lifecycle.py`）、凭证文件登记
（`credential_files.py`）、vault 注入（`vault_provider.py`）、
会话服务残留面（`service.py`）。已查安全未重做：终端会话
形状（session-check-b）、审批/Space/硬线门、Hermes detection
模式本体、sandbox/policy 既有权威。

## 真缺陷与修复

新唯一权威 `src/common/terminal_value.py`（身份/secret 名/
超时委托 `session_value`）：真旗标、argv、配置限额、env
名/值/映射、输出字节、pid、宽限、风险/档位词表、命令文本、
路径/相对路径判定。探针先实证。

1. **假值字符串开闸并冒充 Owner**：`evaluate_shell(
   shell_enabled="false", is_owner="false")` 真值读成通道开
   + Owner，放行执行。现只认真 True；命令/space 形状判定，
   list 命令/space 不再 repr 骑行。flag env 非字符串/非映射
   读关。服务 `enabled()` 回调回 `"false"` 同口径只认真 True。
2. **未知风险读无须批准**：`tier_requires_approval(
   "SENSITIVE"/"garbage", "never_ask")` 回 False。现未知风险
   恒问，档位垃圾回 ask_first；`assess_command` 非字符串
   命令读 dangerous（扫描未完成），不再 str() 化读 safe。
3. **裸字符串 argv 逐字执行**：`execute("echo hi")` 按字符
   拼 argv 执行 `'e'`；list/int 参数 str() 化 repr 执行；
   timeout `"abc"`/NaN 崩在 spawn 之后、子进程不杀。现 argv
   先全判（裸串拒绝、条目须字符串有界），timeout 严格判定
   spawn 前拒绝，communicate 异常先终止登记进程再抛。
   `cap_output` 非 bytes 崩，现读空。`TerminalConfig`
   NaN/负/字符串限额照收，现构造判定拒绝/钳制。
4. **repr 身份骑行**：LocalEnvironment/scope/workspace/
   registry/credential 的 list space/bot/session str() 化成
   repr 工作目录与归属。现逐项判定拒绝/读空；scope 身份
   规范化。workspace 逃逸检查移到 mkdir 之前，符号链接
   组件不再在拒绝途中于根外建目录；`create="false"` 不建。
   lifecycle 缺失/垃圾 status 不再默认 active，list target
   不崩。
5. **env 垃圾进 Popen**：base 非 dict 崩、非字符串值/NUL
   值骑行崩 spawn；passthrough 注册表无上限。现 env 映射
   清洗（名/值判定），passthrough 封顶 256，scrub 裸字符串
   是一个值、非字符串文本读空。
6. **登记/凭证/vault 形状**：registry list pid 崩、NaN
   宽限崩 wait、登记无上限，现 pid 判定、宽限钳制
   [0.1,30]、封顶回收死进程。credential list space/rel
   repr 登记、`"."` 登记成凭证文件，现判定拒绝、条目/空间
   封顶。vault 裸 secret 名逐字拆、list 身份 repr，现走
   secret_names 权威、身份判定，lease env/claim 形状判定，
   注入值非字符串走构建失败 release 不 str() 化。
7. **服务残留**：runner 结果非 dict 崩 `**result`、结果键
   可覆盖 history 的 command/space/risk，现结果清洗且固定
   身份字段最后落；secret provider 回垃圾值骑行，现判定
   不完整注入拒绝；审批单 approval_id/kind/ref/status
   str() 化匹配，现形状判定不匹配即拒。

## 登记残留

- 存量坏行不回写清洗（删数据待 Hughes 批）；终端会话为
  内存面，无存量行。
- detection 模式本体与 PTY/winpty 面未重做（既有登记）。
- 输出擦除只擦长度 ≥4 的注入值（既有口径）。

## 验证

守卫 `tests/test_terminal_check_20261226.py` 先红 5 后绿 5；
回归 computer terminal authority + session-check-b 19 passed
（`--noconftest` 主机高载如实标注，终态以 CI 为准）。
CI 终态、全量 conftest、常驻旧树、Windows 真机终端未验。

## 续批 b：detection 入口与 path_utils（2026-12-26）

PTY/winpty 无实现（`process_registry` 登记后续移植项），本批查
detection 残留面。探针实证：`detect_hardline_command` /
`detect_dangerous_command` / `hardline_scan_incomplete` /
`detect_remote_writes` / `detect_content_rule_keys` 对
None/int/bool/bytes/list/dict 全崩（TypeError/AttributeError），
`sanitize_task_id_for_path` 对代理字符 UnicodeEncodeError 崩；
`assess_command` 对代理字符命令读 safe（shell 根本无法编码）。

修复（判定仍唯一权威 `terminal_value.command_text_or_none`，
新增代理字符拒绝）：五 detection 入口垃圾/超限/NUL/代理字符
fail-closed（hardline 拒绝、dangerous 扫描未完成、incomplete
True、remote_writes 扫描未完成、content keys 空——硬线已拒）；
sanitize digest 用 surrogatepass 不崩，安全名原样不变。

验证：守卫 `tests/test_terminal_check_b_20261226.py` 先红 3
后绿 3；回归 computer terminal authority + terminal-check
合计 22 passed（`--noconftest` 高载标注，CI 终态为准）；
ruff F,E9 净。CI/全量 conftest/常驻旧树/Windows 真机未验。

## 续批 c：网关终端面与服务残留形状（2026-12-27）

范围：网关 per-bot 终端路由（请求/错误/返回形状）+ 服务残留面
（enabled/resolver/store/provider/runner/lease 异常、篡改会话行、
审批 expiry）；首批本体、续批 b detection 入口、shell-check-f
heredoc/token、exit-check 结果判定未重做，探针只临时目录先实证。
判定扩唯一权威 `src/common/terminal_value.py`
（terminal_command_or_none、session/state/result 呈现判定、
terminal_approval_judged），secret 名委托 session_value、vault
码委托 vault_value、结果字段委托 exit_value。

真缺陷与修复：

1. **网关 secret_names str() 化截断**：容器/数字/None 变
   `"['API_KEY']"`/`'123'`/`'None'`，100 字名截成 64 字换变量；
   timeout `True` 读 1.0。现请求判定走 secret_names_or_none
   （垃圾 422、合法长名原样、去重），timeout 只认 int/float。
2. **代理字符命令崩**：`echo \ud800hi` 在审批哈希
   UnicodeEncodeError 裸崩，DEL/bidi 覆盖照建单。现命令判定
   exact 文本拒代理/DEL/C1/bidi，干净 ValueError。
3. **异常原文回吐 + 预留泄漏**：enabled/resolver/store 抛错
   secret 原文崩/回吐；provider 非 Permission 异常原文回吐且
   approval 预留永不释放（重试报 already_consumed）；runner
   抛错原文回吐无历史；lease close 抛错掩盖结果。现全部
   fail-closed 固定文案（vault 只留判定码），provider 失败
   释放预留可重试，runner 失败记 invalid 历史且批准已消费，
   lease close 安全收口。
4. **篡改会话行骑行/崩**：history api_key 原样上屏、pending
   篡改键骑行、一行坏会话 state KeyError 崩。现 _public/state
   走呈现判定清洗（secret 键丢弃、pending 只认判定 digest、
   坏行跳过不崩）。
5. **缺 expiry 审批照执行**：expires_at None/字符串/inf/bool
   读永不过期。现 terminal_approval_judged exact 形状
   kind/ref/space/status + 有限未来 expiry，垃圾不执行。
   配套三处审批替身补真 store 形状（space_id+expires_at）。
6. **网关假形状照回**：connected="false"、history secret、
   五千字 reason、run 结果 api_key 原样回前端，错误 str(exc)
   回吐。现终端端点/bot_computer 返回走呈现判定（只认真
   True、字段白名单、reason 封顶），错误固定文案。

验证：守卫 `tests/test_terminal_check_c_20261227.py` 先红 8
后绿 8；窄回归守卫+terminal 首批/b+authority+session-b+
five4 vault **43 passed**（`--noconftest` 高载标注，终态以
CI 为准）；screen-terminal 套因稀疏树缺 ui2-workbench/index.html
收集失败（既有环境）；ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机终端、真账号。

## 续批 e：影子身份/路径/env/呈现残留（2026-12-28）

范围：终端判定残留形状；首批/b/c、risk a/b/c 已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/terminal_value.py`，命名空间委托 principal 权威、
影子/拆分 secret 委托 org 权威、Windows 茎委托 path 权威，
不另立副本。24 家嘲讽常开，本批还账点：终端身份/凭证路径
换个拼写就是第二份、secret 还能从历史呈现骑行。

真缺陷与修复：

1. **evil 子类钩子崩/冒充**：argv/env/path/相对路径/pid/配置
   限额的 str/dict/int 子类钩子崩判定；evil-eq status 把垃圾
   读成 active/executed 呈现。现 exact 类型判定，状态 exact
   str，审批 exact 先于相等。
2. **命名空间第二身份**：`agent:alice`/`human/alice`/
   `agent.alice`/`space:acme` 照作 bot/space/session 身份与
   裸名并存。现 principal 权威拒绝；`llama3:8b`/café 保留。
3. **相对凭证路径穿越/别名**：反斜杠穿越、百分号编码穿越、
   `CON.txt`、ADS 冒号、PUA、尾点/尾空格照登记。现拒绝；
   café/`console/` 保留。
4. **env 影子重复覆盖**：`" PATH "` 覆盖 `PATH`，`Path`/`PATH`
   并存（Windows 大小写不敏感）。现 clean 首写胜、write 面
   拒绝重复。
5. **呈现 secret/影子骑行**：history command/argv 的 secret
   与分隔拆分 secret、reason/message/flag_env 的 secret/bidi、
   assessment 的 PUA/行首标记/拆分 secret 原样上屏；-0.0
   原样保留。现 command 读空、argv 项掩码、呈现文本读空、
   -0.0 归一。命令判定拒 bidi/DEL/C1/影子字形。

验证：守卫 `tests/test_terminal_check_e_20261228.py` 先红 5
后绿 5；窄回归 terminal 首批/b/c/e+authority **35 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：命名空间终端身份、别名/
编码凭证相对路径、env 影子重复今后拒绝。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机终端、真账号。

## 续批 f（2026-12-28）

范围：终端残留新形状；首批/b/c/e、risk a–d、command 已判定面
未重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/terminal_value.py`（边缘/形状委托 principal 权威），
消费面只消费。24 家嘲讽常开到变态真狠，本批还账点：密钥变量
漏进子进程、输出无界捕获、登记失败漏子进程、cap 边界半截
secret。

真缺陷与修复：

1. **巨 int 崩判定**：`10**400` 崩 config_timeout、history
   ts/timeout、approval now/expiry 的 float() 转换。现先界后
   转换，垃圾读 None/0/拒绝。
2. **边缘第二身份**：`alice:`/`alice-`/`alice..bob`/`a::b`/
   `&#97;lice`/`conin$` 照作终端身份与裸名并存。现委托
   principal 边缘/形状权威拒绝；llama3:8b/café/term_abc 保留。
3. **影子空白 risk/tier**：NBSP 填充 `safe` 读 safe、
   `never_ask` 读该档。现只剥 OWS，影子填充读 unknown/
   ask_first。
4. **密钥变量漏进子进程**：DB_PASS/MYSQL_PWD/DATABASE_URL/
   REDIS_URL/SESSION_COOKIE/MY_PRIVATE/MASTER_PASSPHRASE/
   SIGNING_SALT/MNEMONIC/SEED_PHRASE/BEARER/DSN/
   CONNECTION_STRING 等不命中旧子串表，照进 child_env。现
   分段标记+连接串名判定，evil 名读 secret 剥除；PATH/HOME
   保留。env 垃圾前缀 600 条藏 PATH、scrub 无界迭代物全量
   物化，现 有界扫描收集判定项/islice。
5. **flag/backend/lifecycle evil**：evil str strip 钩子以
   "false" 开通道、evil-eq backend 冒充 local、close 后
   pending_approval_ids 残留读活批准。现 exact 类型、双
   pending 面同清。
6. **登记表假/重/篡改**：假 proc 对象可登记、重复 pid 静默
   劫持他 Space 行、篡改行 secret 字段照上屏、篡改
   space_id/proc.pid 可重定向终止。现只认真 Popen、活 pid
   重复拒绝、行判定后才呈现/终止。凭证登记篡改读面
   `../escape` 照回吐，现逐项复判定。
7. **workspace 垃圾根/候选**：root=0/False/[]/"" 静默读家
   目录默认根、evil-eq 候选读空回工作目录。现只有 None 是
   默认、候选 exact 空才回。
8. **输出捕获**：communicate 全量捕获（50MB 探针）后才 cap；
   cap 边界 secret 半截明文骑行；登记失败已 spawn 子进程
   漏跑。现有界 drain（cap+secret 重叠保留、余计数丢弃）、
   边界 secret 整段擦除、登记失败杀子进程组再抛。service
   篡改 workspace 行重定向 cwd、evil-eq pending 摘要冒充
   命令绑定、pending/state 无界，现工作目录按根+Space+Bot
   重导、摘要 exact 比、pending 64/state 64 上限。vault
   lease 篡改 `_closed="false"` 读真永不 complete，现 exact
   True 才算关。

验证：守卫 `tests/test_terminal_check_f_20261228.py` 先红 7
后绿 7；窄回归 terminal 首批/b/c/e/f **28 passed**、risk
a–d+command **22 passed**、authority **14 passed**
（`--noconftest` 高载标注，终态以 CI 为准；screen-terminal
收集红为稀疏树缺 ui2 基线）；ruff F,E9 净；premerge 脚本
不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：上述密钥变量名今后不进
子进程（vault 注入面不变）、边缘终端身份拒绝、输出字节数
仍精确计数而文本 capped。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机终端、真账号。
