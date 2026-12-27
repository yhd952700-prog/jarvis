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
