# DESKTOP-CHECK-C 2026-12-27

范围：桌面残留面 firewall（inspect/parse/truthy/category/allow/run）
+ about（package/git/build_time/stamped/identity/final）两适配
verdict 回填与输入形状；probe/window_icon/stop_log/platform、
autostart(boot)、shortcut/icon/tray/stop 已判定面未重做，
探针只临时目录先实证全中。判定扩唯一权威
`src/common/desktop_value.py`（firewall/about exact verdict
对 staged facts 精确对账、judged_port/text/root、clean_ps_rows；
secret 键委托 redaction、严格 JSON 委托 atomic_value、
root 委托 boot_value），TS 核心仍是判定权威。

真缺陷与修复：
1. 篡改 verdict 照收：inspect 假 low + auto_modify=true、
   keep_indices=-1 回绕、allow found="false"、about source
   bogus 崩 KeyError、identity="false"、package 假 metadata。
   现两适配 _judge 全 verdict 与 staged facts 精确对账
   （深 exact，bool/int 不混），垃圾中性 RuntimeError。
2. PowerShell 行 secret 骑行：profile Name 容器 api_key 原样
   进输出、public 名十万字、重复键翻 Enabled、NaN 照收、
   十万行无界。现严格 JSON（重复键/NaN 拒）、1MiB/1000 行
   封顶、clean_ps_rows exact 键值+secret 键丢弃、名/地址有界。
3. 形状误读：Enabled 浮点 1.0 读真、NetworkCategory
   True/1.0 读 Private、容器 hash 崩、evil __eq__ 崩。
   现只认 exact bool/int/文本，垃圾读假/Unknown 不调钩子。
4. 端口垃圾：容器/99999/bool 照进脚本拼接或崩。现
   judged_port exact 1-65535，垃圾中性拒绝零查询；
   脚本/timeout 判定，stderr 原文不再回吐。
5. about stamped secret 骑行：commit/backend/frontend 容器
   secret、dirty="false"、branch 十万字、重复键翻 commit、
   build_time 整数/十万字、metadata 容器版本、root 容器崩。
   现 build-info 256KiB 严格 JSON、stamped 字段 exact 有界
   文本清洗、dirty 只认真 bool、root 委托 boot 判定、
   git 缓存形状判定、stdout 有界清洗。

验证：守卫先红 4 后绿 4 passed；窄回归守卫+desktop a/b+
dual firewall/about 真 TS 27 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机 PowerShell、真账号。
