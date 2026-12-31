# HEADER-CHECK-D 2026-12-28

请求头残留新形状核查（header 首批/c 已判定面不重做）。
判定仍归唯一权威 `src/common/http_headers.py`。

## 真缺陷与修复（探针只临时目录先实证）
1. 十六进制点分 Host 照收：`0x7f.1`/`0x7f.0.0.1`/`127.0x1`
   inet_aton 读回环、白名单读陌生 reg-name。现任一标签
   `0x[0-9a-f]+` 形拒绝；`example.com`/`0xample.com` 保留。
2. 冲突漏查：scope 安全头第二值超长/非 str 被跳过读无冲突，
   名单第 65 名起截断漏查。现不可判定值即冲突、名单上限
   512 超限全冲突 fail-closed；同值重复仍不算冲突。
3. 身份头形漏读：getter 回 evil str 子类/bytes/int 时转发/
   中继身份读不在场，可借形冒充本机。现非 exact 非空读
   在场（转发回占位串由调用方 IP 判定 fail-closed，不跑
   子类钩子）；None/空串/空 bytes 仍不在场。
4. Content-Type 参数 CTL 照读主类型：`text/html;\r\nX-Evil: 1`
   /`multipart/form-data;\x00` 照回主类型。现全串 CTL 拒绝
   读空；正常参数保留。
5. 私用区/包围标记头值照骑：U+E000（Co）、U+20E3（Me）
   照存，与其他判定面同口径拒绝；obs-text é/中文保留。

## 验证
守卫 tests/test_header_check_d_20261228.py 先红 5 后绿 5；
窄回归见 journal（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
部署注意：上述拼写/形今后拒绝或读冲突/在场，散文与正常
头保留。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真浏览器/真上游。
