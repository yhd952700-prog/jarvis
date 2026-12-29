# CHAT-CHECK-G 2026-12-28

聊天残留续批 g；chat a/b/c/d/e/f、participant a-d、human a-e
已判定面不重做。判定仍归唯一权威 `src/common/chat_value.py`，
空格 token/标注委托 mascot、影子词委托 retention
`shadow_word`、命名空间身份委托 human participant 权威，
不另立副本。24 家嘲讽常开到他们嘲我们变态真狠；本批还账点：
标题/幂等键空格 token 与标注照骑、leet 状态读 completed
假成功、点/说话人命名空间第二身份、附件段与影子键照骑、
垃圾前缀藏真附件。

## 真缺陷与修复
1. 空格 token 第二身份（`teacher account:alice`/`team nu11`/
   `lead human密alice`）与标注文本（`my pin is 1234`/
   `magiclink<值>`/`credit score750`/`信用分750`/
   `bank_account-<数字>`）照骑标题/标签/幂等键。现 mascot
   权威同判拒绝；`token count 5`/`bank account explained`/
   `password manager notes`/café/中文保留。
2. 影子词表读幻影：`err0r`/`【error】`/`e.rror`/`error。`
   存量状态读 `completed`（伪造成功）、`ev3nt` kind 读
   message、`b0t` role 读空。现 retention shadow_word 折叠
   读真词，未知与影子 `system`/`syst3m` 仍拒。
3. 点/说话人命名空间身份 `tenant.alice`/`speaker:alice`
   照作 principal/共享 thread id 第二份。现 human
   participant 权威同判拒绝；裸邮箱/`llama3:8b`/café/
   `shared-<hex>` 保留。
4. 附件段照骑：`team nu11.txt`/`magiclink<值>.txt`/
   `docs/【alice】.txt`/`nu11.txt`/`my pin is 1234.txt`，
   及影子重复键 `【name】`/`Path` 旁 exact 三元组静默
   忽略第二数据集。现段+stem mascot 同判、影子键整份
   拒绝；`docs/guide.txt`/`password-manager.txt` 保留。
5. 存量附件垃圾前缀藏真行：10 条垃圾吃光扫描切片。
   现便宜垃圾不吃判定封顶（examined 有界 10000）。

## 验证
守卫 `tests/test_chat_check_g_20261228.py` 先红 5 后绿 5。
窄回归与 ruff 见 journal（`--noconftest` 高载标注，终态以
CI 为准）。存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：上述拼写今后拒绝/读真词，
存量此类标题/附件读面清洗/丢弃。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
