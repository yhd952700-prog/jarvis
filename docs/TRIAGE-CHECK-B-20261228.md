# TRIAGE-CHECK-B 20261228

分诊残留新形状核查。首批（容器 secret、verdict 索引、spam 草稿、
信封、日历垃圾行、receipt secret 键）与 inbox-b 已判定面未重做。
探针只在临时目录先实证。判定仍归唯一权威
`src/common/triage_value.py`（枚举折叠走 `enum_value`、敏感键走
`auth_value`/`redaction`、影子/拆分 secret 走 org 权威经
`inbox_value._shadow_or_secret`），不另立副本。24 家对手嘲讽按
Hughes 令一直开到他们嘲我们变态真狠；本批还账点：分诊状态换个
拼写就重开、针换个拼写就绕过分类、secret 换分隔符就进回执。

## 真缺陷与修复

1. **verdict evil 词/计数**：evil str 子类伪造 priority/reason/
   draft/todo 变体并骑进返回 dict，evil 键同骑；float/bool/巨额
   needle_counts 放行越表索引，下游 reasons 回填崩。现 exact
   键/词、计数 exact int 有界、返回规范 dict。
2. **receipt 值面**：拆分 secret/影子文本在良性键下骑行，
   csrf/jwt 同义词键骑行，int/bool 键 JSON 碰撞，-0.0/巨 int
   骑行。现迭代有界判定副本：exact str 键、敏感/影子键拒、
   影子/拆分 secret 值拒、数值有限有界、-0.0 归一。
3. **日历时区崩**：aware/naive 混合 start/end 比较 TypeError
   崩列表面。现读 None。
4. **枚举影子重开**：全角/大写 category/priority/status 读
   other/normal/new，已 sent 分诊影子拼写重开、spam 读 other。
   现 NFKC 折叠后 enum 权威返回规范词；垃圾仍读默认。
5. **草稿/错误影子 secret**：draft_reply/send_error 影子字形与
   拆分 secret 原样骑读面。现判定后读空；正常草稿/café 保留。
6. **针影子绕分类**：全角/PUA/组合标记针拼写不命中，单个 Cf
   让正文整体读空，spam/询盘/urgent 绕过分类。现分类输入先剥
   不可见/影子字形，针匹配走 NFKC+去组合标记折叠面
   `triage_haystack_or_empty`；要点/草稿仍引判定后原文。

## 验证

守卫 `tests/test_triage_check_b_20261228.py` 先红后绿 6 passed；
窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：影子枚举今后折叠为规范词（sent/
archived 不再重开），影子/secret 草稿读空，针影子拼写今后命中
分类。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号/真邮件发送。
