# REDACTION-CHECK-G 20261228

脱敏残留新形状（redaction a-d、leak a-f、pii 已判定面未重做；
e/f 两批停线未做，本批接管）。探针只临时目录、假值先实证：
分隔符拆分标签、命令形口令、environ 括号赋值、新凭据标签、
中文助记词/授权码与空格拆分中文标签、Fly fo1_、PGP MESSAGE
此前脱敏/自检/导出闸三面漏遮且假干净。

修复归唯一权威 `src/common/redaction.py`（REDACTION_VERSION
23→24，升版触发旧日志重扫）+ 独立自检同扩 +
`src/common/leak_scan.py` 导出闸独立规避视图同判，不另立副本：

- 分隔拆分标签 p.a.s.s.w.o.r.d=/p-a-s-s-/p_a_s_s- 折回整词
  （只认已知凭据词+赋值符，拼写游戏不动）；密 码：/验 证 码：
  空格拆分中文标签同折（密码学不动）。
- 命令形口令：gpg --passphrase、zip -P、7z/rar -p、
  openssl -pass pass:、ConvertTo-SecureString -String。
- environ 括号赋值 os.environ["MY_PASSWORD"]="..." 与
  process.env.MY_SECRET="..."。
- 新标签 passcode/activation_code/password_salt/keytab/
  SAMLResponse/seed_hex；中文助记词/恢复短语整行、授权码。
- Fly fo1_ 令牌、PGP MESSAGE 整块。

守卫 tests/test_redaction_check_g_20261228.py 先红 7+1 后绿 8；
窄回归 redaction/leak/scan/pii 各批 101 passed（--noconftest
高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留如实：base64 编码标签、magic/reset/invite 路径段令牌、
裸助记词词表未判（形态与良性文本不可分，宁缺勿误伤）；
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：REDACTION_VERSION 24 触发旧日志重扫一轮。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
