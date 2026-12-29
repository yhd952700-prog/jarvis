# REGISTRY-CHECK-L 20261228

注册表残留面续批 l：变体/覆盖线/命名空间身份、裸邮箱保留、
披露变体/PII 成员、数值主机规范形、params 同义词/影子键、
Space 变体、egress 散文无值提及。registry a–k 已判定面未
重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/registry_value.py`（变体委托 catalog、覆盖线/
命名空间委托 principal、敏感键委托 privacy、影子词委托
retention、PII 委托 redaction、数值主机委托 discovery，
不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **变体/覆盖线/命名空间身份照骑**：`alice•bob`/
   `alice⁄bob`/组合覆盖线/`subject:`/`login:`/`agent:`/
   `chief:`/`human•alice`/`gl0bal_legacy` 照作注册名/错误码
   与裸名并存。现委托 catalog/principal/retention 权威
   拒绝；alice.bob、mary-ann、café、llama3:8b、read:docs、
   a/b、system.status、session.open 保留。
2. **裸邮箱被拒（基线回归）**：`alice@example.com` 被
   secret 形状读空，与 principal 定版矛盾。现裸邮箱保留，
   标注邮箱仍拒绝。
3. **披露成员第二身份/PII**：`docs/alice•bob.txt`/
   `docs/[alice].txt`/覆盖线段/`身份证号-<号码>.txt`/
   `magic_link-<value>.txt` 照骑。现拒绝；notes.txt、
   password-manager.txt 保留。
4. **数值主机第二拼写**：`0x7f000001`/`2130706433`/
   `0177.0.0.1`/`127.1` 与 `127.0.0.1` 两身份登记，
   `[example.com]` 包裹主机照收。现数值形规范为点分四段，
   括号只认 IPv6；`[::1]:8080` 保留。
5. **params 同义词/影子键照骑**：`magic_link`/
   `invite_code`/`passw0rd`/`session_token` 及 `[author]`/
   `4uthor` 影子重复键照进判定 params（嵌套同）。现委托
   privacy/retention 丢弃，author/token_count 保留。
6. **Space 变体照骑**：`[alice]`/`alice•bob`/
   `subject:alice`/`gl0bal_legacy` 照作 envelope Space。
   现拒绝；`global_legacy` 哨兵与裸邮箱 Space 保留。
7. **egress 散文误拒（基线回归）**：无值提及
   `Authorization: Bearer`（句末）、`access/refresh token`
   散文与字段枚举被读 secret，105 条真实 egress 条目在
   integration 基线停止构造。现无值提及/枚举散文保留，
   标签后带值仍拒绝；105 条实测构造全过。

## 验证

守卫 `tests/test_registry_check_l_20261228.py` 先红 6 后绿
6 passed；窄回归 registry c/e/f/g/h/i/j/k/l + definition +
errorcode **60 passed / 1 红**（pricing finite 判定缺
sidecar 稀疏基线，`--noconftest` 高载标注，终态以 CI
为准）；egress 安全测试 46 passed / 66 红（稀疏树缺披露
文件基线，条目构造已恢复）；ruff F,E9 净；premerge 脚本
不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：上述拼写今后拒绝/
丢弃，数值主机存点分形，裸邮箱与 egress 无值散文保留。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。
