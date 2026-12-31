# HOST-CHECK 2026-12-26 主机守卫核查

范围：主机守卫本体判定（HostGuardMiddleware、Host 头解析、白名单条目、trusted hosts 推导、CORS 配置形状）。remote-check-b 已覆盖的裸字符串容器/旗标真值/端口判定、loopback/LAN 地址权威、header-sweep 的畸形 Host 与转发身份头未重做。新唯一权威 `src/common/host_value.py`（白名单条目归一/IP 字面量放行），Host 解析仍归 `common.http_headers.parse_host_header`、IDN 归一归 `common.idna_host`。探针先实证。

## 真缺陷与修复
1. **WS 重复冲突头不查**：HTTP 查重复安全头冲突、WebSocket 不查，`Host: localhost` 在前 + `Host: evil.example` 在后的 WS 握手放行进内层（Starlette Headers.get 先写胜出）。现 HTTP/WS 同口径冲突 fail-closed（WS close 1008），冲突名单含转发身份头与 X-Forwarded-Host/Proto/Port（Docker 网关同源路一并认转发头，不再只认 XFF/Forwarded/身份头）。
2. **白名单条目不归一**：构造只 strip+lower，`LocalHost:8080` / `[::1]:8080` / `localhost.` 配置了却永不命中请求 Host 规范形，`*` / `http://…` 垃圾原样入集冒充已配置。现条目归一归 host_value（与请求面同规范形，封顶 1000），垃圾不入集；`JARVIS_TRUSTED_HOSTS` 裸 `::1` 此前被丢、现可用。
3. **Host 解析不规范化**：`[0:0:…:1]` 不等于 `::1` 白名单、`[::ffff:127.0.0.1]` 与 Origin 的 `::ffff:7f00:1` 两形；`127.1` / `0177.0.0.1` / `0x7f000001` 非规范数字主机照收（解析器口径与白名单口径不一致）；IDN Unicode 主机解析回空、配置静默丢弃。现 IPv6 返回规范压缩形、数字形须规范 IPv4、IDN 归 A-label（下划线内网名保留）。
4. **scope 形状崩守卫**：畸形 headers 对 / method 非字符串裸异常逃逸 500；method 带空白绕过写 Origin 校验；client 字典形状在拒绝日志崩。现头解析走 http_headers 权威畸形 400/1008、method 非字符串/空白带 Origin 按写 fail-closed、client 只认序列首项字符串。
5. **trusted 推导形状**：production 垃圾值（None/0）加 `testserver`，现只有真 False 加；本机 hostname 未归一原样入集，现归一后入集；`HOST=[::]` 时 IP 字面量放行旗标漏开（与通配口径不一致），现同口径。LAN IPv6 同源写请求重拼 Origin 漏方括号恒误杀，现还原。
6. **CORS 配置形状**：allow_origins 非字符串项 str() 化 repr 入名单；allow_methods/headers 与 rate_limit paths 裸字符串逐字拆；max_age 垃圾 int() 崩启动。现只收字符串项、裸串一个条目、max_age 有界判定垃圾回 600。allow_ip_literals 放行 `0.0.0.0`/`[::]`/组播 Host，现未指定/组播不放行。

已查安全未重做：Origin 完整来源精确比对与 yarl 权威、回环同端口/Docker 网关口径、生产 CORS `*` 启动拒绝、TRUSTED_HOSTS 通配滤空。

## 登记残留
- 存量坏配置读面判定不回写清洗（删/改数据待 Hughes 批）。
- LAN/回环同源只认 http（https 同源靠显式 allowed_origins），既有口径未动。
- CI 终态、全量 conftest、常驻旧树、Windows 真机未验。

## 续批 b（host-check-b，同日）
范围：主机命令模型残留面（SandboxSpec/HostCommandDecision 直构与 as_dict 读面、broker 请求形状门 correlation/source）。前批 HostGuard 与 shell-check 已覆盖面未重做，探针先实证。判定扩唯一权威 `src/common/shell_value.py`，不新建第二权威。
1. **SandboxSpec 直构垃圾照存**：network/readonly_fs `"false"`、负/NaN cpu、垃圾 memory、容器 cwd、allowed_binaries 裸串/路径形全存，as_dict 原样骑行。现直构同判定 ValueError，裸串一个程序名。
2. **Decision 直构崩/骑行**：outcome 裸串 as_dict 崩 `.value`、banana 照收；reason/approval/correlation 容器骑行。现枚举串归一、垃圾 ValueError、id 判定。
3. **as_dict 变异垃圾骑行**：command/actor/reason/approval 容器与 sandbox 假旗标原样进审计。现读面清洗，invalid outcome 读 error。
4. **broker 门漏 correlation/source**：容器 correlation 骑行审计、垃圾 source 静默读 other。现形状门拒绝 DENY。
残留：存量坏行不回写（删数据待 Hughes 批）；CI 终态/全量 conftest/常驻旧树/Windows 真机未验。

## 续批 c（host-check-c，2026-12-27）
范围：主机命令危险/提权分类残留面 + 白名单版本读面。前批 HostGuard、host-check-b 命令模型、shell-check 已覆盖面未重做，探针先实证。判定仍归 `danger.py` 分类唯一权威与 allowlist 读面，不新建第二权威。
1. **引号/路径前缀绕提权**：`"runas"`、`C:\Windows\System32\runas.exe`、`.\runas`、`(runas …)`、引号/全路径 schtasks/sc/reg 全绕过 DENY；`Start-Process -Verb:RunAs` 与 `-Verb 'RunAs'` 同绕。现程序名认命令位置形状（裸名/引号/路径前缀/括号调用符），Verb 认冒号与引号形。
2. **引号/路径/长旗标绕危险确认**：`"del" /s`、全路径 format、`"shutdown" /s`、`rm --recursive --force`、`rm -r -f`、`Remove-Item -r -fo` 全绕一次确认。现同口径认。
3. **版本清单元数据无界骑行**：篡改版本文件十万字 updated_at/updated_by、天文 count 原样进设置页，版本目录塞多少列多少。现展示封顶 50、元数据有界单行、超条目上限 count 读 -1、文件超 1MiB 不读。
4. **回滚报错回吐/裸崩**：超长 secret 形 version 原样进异常、超长文件名 OSError 裸崩。现名长封顶、报错中性不回吐；白名单主文件超 1MiB 按损坏 fail-closed 不整读。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删）；编码/拼接命令仍是字符串层判定固有限制（模块头已如实登记）；CI 终态/全量 conftest/常驻旧树/Windows 真机未验。

## 续批 d（host-check-d，2026-12-27）
范围：主机残留面——capability 匹配分词/forbidden 变体/allowed_cwds、validate 路径根、local_executor argv、induction 来源、enablement 开关。前批 HostGuard、命令模型、danger+allowlist 未重做，探针只临时目录先实证。判定扩唯一权威 `src/common/shell_value.py`（command_argv/forbidden_arg_hit/cwd_under_roots/enablement），三面委托不另立副本。
1. **引号禁用参数绕过授权**：匹配分词 posix=False 保引号（`"--force"` 永不等于禁用 `--force`，grant 命中），执行器 POSIX 分词去引号（`--force` 真执行）；执行器同时把未引号 Windows 路径打碎（`C:\work`→`C:work`），四件大事分类漏 `C:\...\del.exe`。现单一 argv 权威：引号定界去除并拼接、反斜杠字面保留、未闭合引号 fail-closed，匹配/校验/执行同 token。
2. **cwd `..` 穿越 allowed_cwds**：前缀比对放行 `C:\work\..\evil`、`/home/u/work/../../etc`。现词法折叠 `..`/`.`、区分盘符绝对/相对/根/相对，validate 路径根同委托。
3. **禁用参数组合形**：`-fr`、`-r -f` 绕 `-rf` 禁令，`--force=true` 绕 `--force`。现长旗标认 `=值` 形、短簇认字母并集；`--force-with-lease` 是另一旗标不误杀。
4. **注册后篡改授权**：frozen grant 经 object.__setattr__ 改 program 照匹配；`allow_legacy_glob="false"` 真值开 legacy glob；description/sandbox 垃圾照注册。现存判定拷贝（裸串一个条目）、match/all 返回拷贝、legacy 只认真 True、description/sandbox 判定。
5. **诱导来源冒充**：str 子类 `__eq__` 恒真冒充 `owner_direct` 跳过诱导判定。现来源 exact 类型、文本 exact 拷贝，垃圾读 other。
6. **enablement 形状**：evil str 子类 strip/lower 钩子崩且 secret 外抛，describe 原样回吐十万字 env。现 exact 有界判定、只回吐已知开关拼写。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删）；符号链接/8.3 短名 cwd 词法判定不解析（执行器 is_dir 跟随，登记待真机面）；CI 终态/全量 conftest/常驻旧树/Windows 真机未验。

## 续批 e（host-check-e，2026-12-27）
范围：主机残留 exact/secret/zone 形状 + HostGuard 篡改面。前批 HostGuard、命令模型、danger+allowlist、capability/validate/local_executor/induction/enablement 未重做，探针只临时目录先实证。判定仍归 `src/common/host_value.py` + `http_headers.parse_host_header`（secret 形委托 redaction），不新建第二权威。
1. **evil 子类钩子造主机**：str 子类 strip/lower/split 钩子把 evil.example 读成 localhost/127.0.0.1，三判定全 isinstance 放行。现全 exact 类型、长度先判。
2. **% 切分放行 IPv4**：`127.0.0.1%evil`、`8.8.8.8%25x` 切分后读 IP 字面量放行，与 Host 解析面分裂。现 % 只认 IPv6 zone 形（zone 形状判定，空 zone 拒绝不静默丢弃）。
3. **secret 形主机入白名单**：origin/cors 已拒、host 未拒，照入 trusted hosts/日志。现 parse_host_header 委托 redaction 拒绝。
4. **裸 IPv6 zone 身份分裂**：配置 `fe80::1%eth0` 归一丢 zone 变 `fe80::1` 扩宽到无 zone 请求，方括号形保留。现两形同身份。
5. **HostGuard 构造后篡改**：改 allowed_hosts/allow_ip_literals="false"/evil set __contains__ 恒真，evil Host 放行。现判定快照读面，公开属性篡改无效。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删）；CI 终态/全量 conftest/常驻旧树/Windows 真机未验。

## 续批 h（host-check-h，2026-12-28，接管停线 host-g）
范围：主机残留新形状；host a–e、header-c、origin-e、cors-f 已判定面未重做，探针只临时目录先实证。判定仍归 `host_value` + `http_headers.parse_host_header` + `idna_host`（不可见判定新增于 idna_host，空白字形集委托 principal），不新建第二权威。24 家嘲讽按 Hughes 令常开到变态真狠。
1. **不可见字符第二拼写读真回环**：BOM/ZWSP/WJ/SHY/180E/034F/3164/FFA0/115F/17B4/变体选择符拼的 localhost 被 UTS46 映射剥掉读真主机。现 parse/normalize/to_ascii 同拒，ZWNJ 上下文 IDN 与真 IDN 保留。
2. **垃圾/重复/非字符串前缀藏真主机**：allowed_host_set、JARVIS_TRUSTED_HOSTS、allow_origins 推导、HostGuard allowed_origins 只扫 1000 原始行。现有界扫 10000 收集至 1000 distinct（string_items 扩 scan/collect 参数，默认不变）。
3. **zone 身份分裂**：RFC6874 `%25eth0` 与 `%eth0` 互不命中、is_ip_literal 大写 zone 读假。现三面同归一。
4. **ASCII 标签超 63 照收**：永不命中条目冒充已配置。现与 IDN 面同拒，63 保留。
5. **Unicode 空白包裹条目**：normalize 全 strip 读真主机而请求同形拒绝。现只剥 OWS 两面同口径。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删）；zone 名恰以 25 开头且长于 2 的接口名按 RFC6874 编码读（登记）；CI 终态/全量 conftest/常驻旧树/Windows 真机未验。

## 续批 i（host-check-i，2026-12-28）
范围：主机残留新形状；host a–h、header-d、origin-e、proxy-d、webpush-b 已判定面未重做，探针只临时目录先实证。判定仍归 `idna_host`（新增伪 A-label 判定）+ `http_headers.parse_host_header`，proxy/url 面委托，不新建第二权威。24 家嘲讽按 Hughes 令常开到变态真狠。
1. **伪 A-label 照收/裸崩**：`xn--a`/`xn--abc`/`xn--invalid_punycode`/`xn--n3h` 被 Host 白名单与 proxy 面照收（出站面早已拒绝），同一拼写进 Origin/URL 面让 yarl host 解码抛 UnicodeError 裸崩（攻击者 Origin 500）。现 idna_host 唯一判定真 A-label 往返同形，parse/normalize/proxy/url 下划线面同拒，yarl host 解码失败读判定拒绝；真 A-label/真 IDN/下划线内网名保留。
2. **IDN 双尾点照收**：`münchen.de..` 归一读真主机，ASCII 双尾点与 Origin/URL 面早已拒绝。现 to_ascii 只剥一个尾点、残留尾点拒绝，parse 面同判；单尾点 FQDN 保留。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删）；CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
