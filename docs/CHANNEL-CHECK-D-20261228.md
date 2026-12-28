# CHANNEL-CHECK-D 2026-12-28

渠道核查续批 d。判定仍归唯一权威 `src/common/channel_value.py`；
形状/边缘委托 `principal_names`，拆分 secret 委托
`distill_value.secret_shaped`，不另立副本。channel a/b/c、
discord-check 已判定面未重做，探针只临时目录先实证全中。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **边缘/编码/注入第二身份**：`.telegram`/`(telegram)`/
   `telegram,`/`&#116;elegram`/`%74elegram`/`(null)`/`conin$`/
   `telegram;rm` 照作渠道名与裸名并存；入站 space/employee/
   sender/session/conversation 同病。现委托 principal
   shape+edge 判定拒绝；`whatsapp_business`、WhatsApp JID
   `1555@c.us`、负数 chat id、`telegram:123` 保留。标签面
   split secret 读空。
2. **垃圾前缀藏真行**：1000 条垃圾吃光 enabled/whitelist/
   known 扫描帽、10000 条垃圾成员藏真成员、25 条空 embed
   field / interaction option 藏真项、101 条重复
   allowed_updates 整份拒绝。现有界扫描 100000/10000
   收集判定行至原输出帽，影子 deny 仍覆盖。
3. **拆分/编码 secret 照骑**：`s,k-…`/`s(k-…`/`&#115;k-…`/
   `%73k-…` 照进审批卡、embed、interaction option（明文
   早已拒绝）。现委托 distill 拆分 secret 权威；
   `100% coverage` 散文保留。
4. **影子空白/前导零第二拼写**：NBSP/全角空格填充的渠道名、
   凭据、channel/telegram id 被 Python strip 吞掉照收；
   `00123`/`0`/`-0` 是第二 id。现只剥 OWS、影子空白拒绝，
   前导零/零 id 拒绝。
5. **embed/interaction 残留**：垃圾 timestamp 照骑、黑色
   color 0 被丢、interaction type 巨 int 照骑、command
   name secret 照骑。现 timestamp 只认 ISO 形，color 0
   有真内容时保留（孤身默认 0 仍是空 embed 不占名额），
   type 封顶 0..100，command/option 名 secret/边缘拒绝。

## 验证

守卫 `tests/test_channel_check_d_20261228.py` 先红 6 后绿 6；
窄回归 channel 首批/b/c/d + discord + closed sweep
**30 passed**（`--noconftest` 高载标注，终态以 CI 为准；
中途 discord 空 embed color 0 回归当轮修）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：边缘/编码/注入渠道与
入站身份今后拒绝，影子空白填充与前导零 id 拒绝，拆分
secret 文字不入卡/embed/option。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真渠道账号。
