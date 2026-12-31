# DISCORD-CHECK 2026-12-28

范围：Discord 适配器残留新形状；channel-check 已判定面
（embed/interaction 字段、webhook 公网 URL、snowflake 形状）
委托 channel_value，secret 文字委托 distill
`secret_shaped`，extra 清洗委托 token_value，不另立副本。
新唯一权威 `src/common/discord_value.py`。24 家嘲讽常开到
变态真狠，本批还账点：bot token 发任意主机、@everyone
默认解析、secret 正文照发、空应答假连接、raw token 骑行。

探针（只临时目录）实证并修复：
1. base_url evil/http/metadata/lookalike/非标端口照收，
   bot token 将发任意主机；篡改后发送前不重判定。现只认
   Discord 官方 https（canary/ptb/discordapp 同），构造与
   每次发送前重判定，凭据 exact 判定。
2. 正文 secret/拆分 secret/5000 字照发；allowed_mentions
   缺席时 Discord 默认解析 @everyone/@here/角色，
   mention_everyone="false" 也照 ping。现 secret 拒绝、
   2000 字上限、allowed_mentions 恒显式（exact True 才
   everyone，否则 parse 空）。
3. 空 embed 垃圾前缀吃光 10 名额藏真 embed；edit/delete/
   DM/user/guild/slash/interaction id 第二拼写照骑路径。
   现收集判定 embed、snowflake 一身份（无前导零）。
4. get_channel_messages limit 字符串崩、bool/0/负数照发，
   坏行崩整表，secret 正文/用户名/token extra 照骑，
   mention_everyone 假值字符串读真。现 limit/游标判定、
   坏行跳过垃圾前缀不藏真行、secret 读空、extra 空。
5. connect {} 假 CONNECTED、list 崩、垃圾 id/secret
   用户名照骑日志。现须判定 id+用户名才连接。
6. slash name 任意形状、description/options secret 与
   api_key 键照发、guild/app id 垃圾照骑。现 name 形状、
   options 已知键递归判定、secret/影子键拒绝。
7. parse_interaction raw 原样骑 interaction token；
   respond id/token 路径注入、正文 secret 照发。现 raw
   清洗去 token，id/token 判定。
8. guild/user/member/channel/slash 读面 raw extra secret、
   计数 bool/巨数、id 不一致照骑，垃圾前缀藏真 guild。
   现字段判定、extra 清洗、id 对账、行扫描收集。
9. webhook 任意 https 主机照收（正文发任意主机）、影子
   名双份、篡改注册表不重判定、应答无界/重复键。
   现只认 Discord 官方 webhook URL、NFKC 一名、发送前
   重判定、16MiB 有界严格 JSON。
10. 传输 method/path/params/body secret 照发，应答无界
    重复键/NaN，错误 body 原文回吐，异常原文回吐。
    现全判定、严格 JSON、错误只留状态/类型名；Discord
    错误信封 {code,message} 不假成功（删除/回应）。

验证：守卫 tests/test_discord_check_20261228.py 8 passed
（基线树无 discord_value 收集红，探针先实证全中）；
窄回归 discord+channel b/c+figma-b+clickup-b 32 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除
（channel-b allowed_mentions 期望配套 parse 空，未降断言）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：自定义 base_url 今后
拒绝须官方，webhook 只认 Discord 官方 URL，secret 形正文
拒绝发送，@everyone 须 exact mention_everyone=True。
未验：CI 终态、全量 conftest、常驻旧树、真 Discord
账号、Windows 真机。
