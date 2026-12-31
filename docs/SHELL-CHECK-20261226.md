# Shell 核查 2026-12-26

范围：host-command shell 面本体判定——请求形状（broker）、
危险/提权分类（danger）、参数校验/四件大事（validate）、
诱导识别（induction）、能力授予（capability/policy）、
白名单落盘（allowlist + 网关写面）、审批指纹（approval）、
确认开关（confirm）、启用闸（enablement）、唯一执行面入口
（local_executor）、WorldInterface shell 路由与 shell gate。
已查安全未重做：terminal 本体（terminal-check）、终端会话
形状（session-check-b）、detection 模式本体、sandbox/policy
既有权威。

## 真缺陷与修复

新唯一权威 `src/common/shell_value.py`（secret 名/id 委托
`session_value`、命令文本/真旗标委托 `terminal_value`）：
真旗标、命令、actor、token、program（单个程序名不许路径）、
有界字符串列表（裸串是一个条目）、capability 名、时长、
cwd 根（根目录本身拒绝）、描述、metadata。探针先实证。

1. **形状垃圾崩/ repr 执行**：list 命令崩 danger/validate/
   induction 分类器，`_argv_for` 把 list 命令 str() 化成
   `['[echo,', 'hi]']` 执行；`use_shell="false"` 真值开真
   shell。现非字符串命令分类读提权级拒绝、校验 DENY、
   执行拒绝；只有真 True 武装 shell；broker 入口整请求
   形状判定 DENY（actor/adapter/cwd/capabilities/metadata/
   space/bot/secret/timeout）。
2. **裸串拆字绕过授予**：`forbidden_args="-f"` 逐字拆成
   `['-','f']`，禁令永不命中，`git status -f` 照样匹配；
   `allow_shell="false"` 覆盖 `use_shell=True`；重复
   capability_id 静默覆盖先前较窄授予；list program/id
   崩注册/匹配/撤销。现注册逐字段判定（bool 字段须真
   bool、program 单名、列表有界、重复 id 拒绝），匹配同
   口径复判，裸串是一个条目。
3. **白名单文件整表不 fail-closed**：重复 id 后行覆盖、
   超 50 条照载、`max_seconds=NaN/inf/True`、换行巨 id、
   路径 program（`../../evil`）、根目录 allowed_cwds、
   巨描述/列表全过校验；未知非字符串键崩校验；
   `entries_to_capabilities` 直转垃圾铸授予。现逐字段有界
   判定（program 不许路径、allowed_cwds 不许根目录、
   max_seconds 有限 <=3600），重复/超限整表读损坏空名单，
   直转任一坏条目整表空，`save_allowlist` 写前同判定零
   写入，网关 StrictBool + 字段界。
4. **审批指纹缺执行身份**：批准只绑 command/adapter/
   use_shell/actor/cwd/capabilities，同一命令换 Space、
   换 Bot、换 secret 集、换来源、换超时照样命中已批
   批准并执行。现指纹加 source、有效 Space/Bot（含
   metadata 回落，与执行面同口径）、secret 名集、超时；
   旧摘要缺新字段读空身份，旧批准只能命中同空身份请求。
   capabilities 裸串逐字拆、不可哈希条目崩，现裸串一个、
   垃圾读不可匹配哨兵；审批 id 垃圾读 False；存量坏行
   （坏 id/未知 status/垃圾时刻）跳过或读过期，不铸可批
   准/已批准行、不崩账本。
5. **校验根目录拆字**：`allowed_roots="/"` 逐字成根，
   规范化后任意绝对路径都在根内。现裸串是一个根、根
   目录本身拒绝、垃圾根读无根（fail-closed）；非字符串
   命令四件大事读 unknown 强制审批。
6. **World/shell gate 形状**：params/metadata list 崩、
   list command/space/bot repr 骑行、secret/capability
   裸串逐字拆、authorize 回 `"false"` 真值放行、空/list
   human_arm_token 武装或崩。现路由逐字段判定拒绝
   （ActionResult 失败不崩）、裸串一个名、authorize 只认
   真 True、武装须非空有界文本 token。
7. **开关假值**：`set_confirmation_enabled("false")` 存成
   True；enablement 非字符串崩、全权回调 `"false"` 真值。
   现确认开关只认真 bool（垃圾拒绝不落盘），启用闸非
   字符串读关、全权只认真 True。

## 登记残留

- 存量坏行读面跳过/读过期不回写清洗（删数据待 Hughes 批）。
- SandboxSpec 仍是意图记录非 OS 沙箱（既有口径，未改宣称）。
- detection 模式本体与 PTY/winpty 面未重做（既有登记）。

## 验证

守卫 `tests/test_shell_check_20261226.py` 先红 5 后绿 5；
回归 host-command capability/approval/enablement/shell-gate/
broker/world/full-authority + terminal-check
（`--noconftest` 主机高载如实标注，终态以 CI 为准；
shell-gate 1 红为缺 AUDIT_DB_PATH 环境，带临时路径复跑绿）。
CI 终态、全量 conftest、常驻旧树、Windows 真机未验。

## 续批 b（残留面）

前批已合 integration 为祖先，本批不重做，查残留：
请求直构、metadata 伪造、harness 旗标。

1. **请求直构照存**：list 命令、`use_shell="false"`、NaN 超时、
   裸串 secret/capability、容器 actor/source/cwd/space 全存，
   靠 broker 入口才拒。现 `request_fields_or_none` 唯一权威，
   直构同判定、裸串一个名、垃圾 ValueError；broker 空命令
   哨兵改 `invalid`。
2. **metadata 伪造骑行**：`approval_id/token/dangerous/
   confirm_state` 照进请求，危险/确认结论可由调用方预置。
   现 `metadata_or_none` 剥保留/敏感键（嵌套同），space/bot
   回落键保留。
3. **harness 假旗标/结果别名**：`enabled/simulate/
   fail_closed_audit="false"` 真值读；FakeExecutor 结果与
   调用方同对象可变异。现只认真 bool、结果进出拷贝。

守卫 `tests/test_shell_check_b_20261226.py` 先红 5 后绿 5；
回归 shell-check+broker/capability/approval/full-authority
62 passed（`--noconftest` 高载标注，CI 终态）。

## 续批 c（CLI REPL 残留面）

前两批已合 integration 为祖先，本批不重做 host-command 面，
查交互 shell REPL（`src/cli/shell_commands.py`；判定仍归 TS
核，形状新唯一权威 `src/common/shell_cli_value.py`，命令文本
委托 `terminal_value`、描述/token 委托 `shell_value`；
brace_expand 已有界 fail-closed 实证未改）。

1. **裸串逐字拆**：`echo 'abc'` 回 `a b c`、`agent 'help'`
   读 `h`、`set 'ab'` 铸变量 a=b。现裸串是一个参数。
2. **容器崩/repr**：容器 args 崩 TypeError 或 agent 回吐
   `['x']`，非字符串/代理字符/NUL 命令行裸崩或照回。现
   入口判定回 error dict，不记录历史。
3. **ShellCommand 直构垃圾**：容器 name/描述、非 callable
   handler、裸串 aliases 照存，一坏条目崩全部 help。现
   直构同判定（name/aliases 小写归一）、注册表读面跳坏行、
   handler 结果非 dict 读 invalid。
4. **别名/篡改状态**：`vars` 回活 dict，调用方变异改会话；
   篡改 variables/history/count 照出或逐字拆。现读面清洗
   拷贝、裸串历史读空、计数垃圾读 0。
5. **无界**：变量名/值/个数、历史无上限。现变量名
   `[A-Za-z_][A-Za-z0-9_]*` 有界、值/个数/历史封顶；
   handle 入口 session/command/limit 形状判定。

守卫 `tests/test_shell_check_c_20261226.py` 先红 5 后绿 5；
回归 shell-check a/b + dual shell-cli 18 passed、CLI shell
+ five23 38 passed（`--noconftest` 高载标注，CI 终态为准）；
ruff F,E9 净。存量坏行不回写（删数据待 Hughes 批）。

## 续批 d 2026-12-27
范围：shell_cli 双引擎契约适配残留面（envelope/build/unwrap/
client/sidecar/judge）；shell 本体/请求/CLI REPL 前三批、TS
判定核心未重做，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/shell_cli_value.py`，
委托 `failure_value`，params 委托 `token_value` 清洗）：
1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾读 `global_legacy`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃，缺/垃圾 Space 仍
   `MissingSpaceError`；help 的 name_token/cat_token 整数
   等值事实保活（通用密钥清洗会误删致 help 分组塌陷，
   token_value 清洗加 extra_numeric_keys 白名单）。
3. 非映射 response 崩 unwrap，容器 error name/message repr
   回吐、拒绝 params secret 骑行。现中性判定，真 TS 拒绝
   仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   信封零触达 sidecar，malformed fail-closed；`judge()`
   params 同判定不裸 `dict()`。

守卫 `tests/test_shell_check_d_20261227.py` 先红 5 后绿 5；
回归守卫+dual shell-cli+shell a/b/c 23 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、真 sidecar 判定、
Windows 真机、真账号。

## 续批 e 2026-12-27
范围：shell_cli verdict 回填残留面（九 method 调用方回填）；
shell 本体/请求/CLI REPL/适配信封前四批、TS 判定核心未重做，
探针假 judge 先实证全中。

真缺陷与修复（判定扩唯一权威 `src/common/shell_cli_value.py`
`shell_cli_verdict_or_none`，只认 TS 真发精确形状且与 staged
facts 一致，垃圾中性 contract 拒绝 fail-closed）：
1. history `start=-1` 回绕末条、count/total 999 假计数、容器
   start 崩、raise 垃圾 source 崩。现 start 界内、total/count
   与 history_len 对账、raise source 须有对应 error 事实。
2. help detail 无命令崩、list 假 total/999 token 崩、垃圾
   action 落 list 分支 secret 骑行。现 detail entry 与
   target_match 对账、groups token 集与 entries 事实对账
   （去重/分类/总数），垃圾 action 拒绝。
3. set 垃圾 action 绕 usage 真设变量、unimplemented 垃圾
   action 空 args 崩、execute_plan 垃圾 action 照执行 handler
   且 `record="false"` 真记录计数、execute_wrap 垃圾吞
   handler 异常/`wrap_error` 无异常报 None。现 action 与
   facts 对账（args_len/args_truthy/cmd_present/handler_error），
   record 只认真 bool 且与 source 先后一致。
4. assemble status/vars 假计数 secret 骑行、exit 缺 running
   崩；handle_plan 垃圾 action 落 help 分支、handle_outcome
   容器/999 exit_code 原样返回。现 shape=kind、计数与 facts
   对账、exit running 恰 False、exit_code/print_kind 与
   outcome 对账。

守卫 `tests/test_shell_check_e_20261227.py` 先红 6 后绿 6；
回归守卫+shell a/b/c/d+dual shell-cli（真 TS）29 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 f 2026-12-27
范围：detection shell 残留面（shell_heredoc 公开入口、
shell_tokens lexer、fetch_exec heredoc_scan_sources）；
host-command/CLI REPL/适配信封/verdict 前五批未重做，
探针只临时目录先实证全中。

真缺陷与修复（判定扩唯一权威 `src/common/shell_value.py`
detection_command_or_none/detection_flag/token_start_or_none/
shell_names_re_or_none）：
1. **假值串旗标遮代码体**：`mask_code_consumers="false"` 真值，
   扫描器要求 python/osascript 体可见却被遮掉；
   `code_consumers="false"` 同。现只有真 True 遮代码体，
   垃圾读严格可见侧，cat 数据体照遮。
2. 非字符串命令崩 masker 或读假空（无 heredoc 体）、容器
   secret 骑行、evil str 子类 hook 进扫描器。现 exact str
   （无长度上限，parser budget 界扫描量），垃圾中性
   ValueError 零回吐；spans 垃圾读 None（不能判定）绝不假空。
3. tokens `start=-1` 回绕造假 span、True 读 1、容器崩。
   现 exact int 界内，垃圾读 None（调用方 fail-closed）。
4. scan_sources `floors` 垃圾真值、shell_names_re 容器崩
   缓存。现 floors 只认真 True，pattern exact 有界文本。

守卫 `tests/test_shell_check_f_20261227.py` 先红 4 后绿 5；
回归守卫+shell a/b/c/d/e+dual shell-cli+terminal-check
39 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。存量坏行不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
