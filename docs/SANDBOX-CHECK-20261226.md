# SANDBOX-CHECK 20261226 沙箱判定面核查

唯一形状权威 `src/common/sandbox_value.py`（true_flag/readonly_flag/
bounded_positive_int/number/timeout_or_default/first_timeout/
risk_tier/text_or_empty/dict_or_empty/str_list/command_list）。
沙箱是否放行 bind/env/网络模式仍归 TS 安全核
（`src.computer.sandbox_policy` 适配面），本批只修形状判定，
fail-closed。policy-check 已覆盖 binds/allowed_roots 裸字符串与
mount read_only bool 读，未重做。

真缺陷与修复：
1. 网络门 bool() 读：技能沙箱 `effective_network` 声明与审批同为
   `"false"`/`1` 即联网；外部插件 `network`/`approved_network`
   同为 `"false"` 即联网，`approved:"false"` 过首跑门，技能
   `enabled:"false"` 照跑，正式运行时 env 网络同类。现网络只认
   真 True（声明∧审批），enabled/approved 走 bool 权威判定。
2. 隔离保证 tier 形状：`" CRITICAL "`/未知 tier 在武装时降级
   继续落宿主、int tier 崩；`enforce:"false"` 与
   `requires_untrusted_code:"false"` 形状垃圾。现 tier 规范化、
   未知读 CRITICAL，垃圾 enforce 武装、只有真 False 跳过不可信
   代码门。
3. backend limits/result 形状：`network_access:"false"` 开网络
   （docker 不加 --network=none、manager network_mode 放行）、
   负/垃圾 memory/cpu/pids、inf 时限、allowed_syscalls 裸字符串
   逐字、from_dict 非 dict 崩；ExecutionResult `success:"false"`
   读成功、未知 status 崩、stdout list 骑行。现构造即判定，
   未知 status 读 FAILED 且 success 落 False。
4. 执行形状门：裸字符串 command、list 形 env/volumes、非字符串
   条目此前崩或 str() 化成 repr 路径/值。现 manager 与每 backend
   直调同走形状门 REJECTED；timeout 垃圾/负/inf/巨值走
   first_timeout（默认或钳制），不再崩或变无超时。
5. models/store 存量坏行：limits network `"false"`、未知 status
   崩、stdout list、坏日期/非 dict limits 崩；store 一条坏行整
   库清零、get_stats 因 SandboxResult 无 success 属性必崩、
   list id 崩 get。现逐行跳坏行保好行，success 只认 completed，
   统计/过滤/get 形状判定。
6. manager 选择形状：preferred 裸字符串逐字拆、字符串 backend
   名 required 未知时 AttributeError、enable_docker `"false"`
   照注册。现裸字符串一个名字、名字解析枚举、未知 required
   RuntimeError 拒降级、只有真 True 注册 docker。
7. 技能/外部插件沙箱其余形状：entrypoints/limits/args 非 dict/
   list 崩、args 裸字符串逐字、timeout int(垃圾) 崩/巨值无界、
   secret_env list 崩且值 None/list str() 化进子进程 env、
   allow_network `"false"` 联网。现逐项判定拒绝或钳制（技能
   300s、外部 300s 上限）。
8. selfmod 隔离运行：command 裸字符串逐字 exec、command_from
   [123,None] str() 化、dict 变 keys、timeout str 崩/NaN 永不
   超时/inf、memory str 在 preexec 崩、poll 垃圾崩。现形状非法
   SandboxError 拒绝，命令只认字符串 argv。
9. 配置与适配面：`plugins.sandbox.timeout_seconds: inf` 让
   int() OverflowError 崩配置加载、bool 读 1 秒、巨值无超时；
   sandbox_policy env/spec/config str() 化、privileged 垃圾
   骑行到 TS 核。现垃圾回默认 30、巨值钳 3600，适配面形状
   非法 SandboxPolicyError 拒绝。

已查未重做：TS 安全核 bind/env/network 判定、Space 绑定
fail-closed、审计钩子读/写/网络/ctypes 拦截、脚本哈希复检、
首跑审批表、gVisor/Docker/Monty/RestrictedPython 可用性诚实
回报、selfmod 密钥 env 剥离与输出尾截断。
残留：存量坏行跳过不回写清洗（删数据待 Hughes 批）；空
script_sha256 仍按既有口径不复检（安装面保证记录）；真
gVisor/Docker/Windows 低完整性未验；CI 终态为准。
