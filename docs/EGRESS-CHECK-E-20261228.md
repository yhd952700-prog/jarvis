# egress-check-e 20261228

范围：出站残留内网白名单/显式代理回落/影子键/分隔 secret/evil
形状；egress 首批（net_guard assert/resolve/pin/local-target）、b
（percent-host/bad-port/classify/allowlist）、c（embedded IPv4/
internal hostname/pin record）、d（ISATAP/SIIT/Teredo/组合标记/
pin 枚举/无界填充/scheme-userinfo）已判定面未重做，探针只临时
目录先实证全中。判定仍归唯一权威 `src/common/admin_value.py`，
net_guard 消费；影子折叠委托 principal 唯一权威。

真缺陷与修复：
1. 内网后缀主机（`.internal`/`.local`/`.onion`/`.corp`/
   `.home.arpa`，含 `metadata.google.internal`）照进 Owner
   白名单，走代理时以可信身份跳过 DNS 层，代理侧解析到
   元数据/内网。现 `validate_allowlist_entry` 委托
   `internal_hostname_shape` 拒绝（localhost 早已拒绝）。
2. 显式代理为空/垃圾时回落环境代理判「走代理」，客户端实际
   直连或失败，守卫却跳过 DNS 层。现显式代理非 None 时只判
   显式值，绝不回落环境。
3. 白名单条目影子重复键（全角 `ｈost`/`HOST`/`ｌabel`/
   `ｅｘpires_at`）静默忽略、与 exact 键双身份。现
   `allowlist_entry_keys_ok` 整份拒绝，未知 exact 键仍透传。
4. label/reason 分隔拆分 secret 只认空格/`/`/`.`/`_`，反斜杠/
   冒号/竖线/井号/@/逗号/分号/括号/波浪/加号/等号分隔照骑
   白名单文件与审计。现 compact 只留字母数字+连字符重组同判，
   token 窗口同口径。
5. `_entry_expired` evil datetime 子类 `now` 跑 tzinfo 钩子崩、
   evil str 子类 `expires_at` 跑 eq 钩子。现 exact 类型判定，
   垃圾 now 读真时钟、垃圾 raw 按已失效。

验证：守卫 `tests/test_egress_check_e_20261228.py` 先红 5 后绿
5；窄回归 egress 首批/b/c/d/e 26 passed（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏
树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿
轮，本线未删数据）。部署注意：内网后缀白名单条目今后拒绝、
存量此类条目读面跳过；显式空/垃圾代理今后按不走代理校验。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真
代理/网络/账号。
