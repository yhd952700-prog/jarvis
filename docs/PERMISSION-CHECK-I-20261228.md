# PERMISSION-CHECK-I 2026-12-28

权限残留命名实体/注入分隔第二身份、连字展开绕帽、
垃圾前缀藏行、实体拼写保护规则丢失、声明填充藏保留
操作；permission a-g、grant a-m、consent k 已判定面未
重做，探针只临时目录先实证全中。判定归唯一权威
`src/common/permission_value.py`，命名实体委托 grant
权威，不另立副本。24 家嘲讽常开到变态真狠，本批还账
点：权限身份换个实体/分隔拼写就是第二个人、垃圾行
能把真 id/真 deny 藏掉。

## 真缺陷与修复
1. **命名实体第二身份**：`alice&sol;bob`/
   `alice&colon;ads`/`alice&commat;bob`/`alice&Tab;bob`/
   legacy `alice&ampbob`/`caf&eacute;` 照作 id/actor/
   bot: 裸段/profile-policy 名，`pay&lowbar;invoice`
   照作工具/操作，与裸名并存（consent k 已拒同一
   形状）。现拒绝；`AT&T`/`fish & chips` 散文、邮箱、
   `memory.search` 保留。
2. **注入分隔第二身份**：`alice;bob`/`alice|bob`/
   `alice<bob`/`alice>bob`/`alice?bob`/`alice#bob`/
   `alice,bob` 照作 id/actor/名，`pay;invoice` 照作
   工具/操作，下游列表/日志一拆为二。现拒绝；
   `file:read`/`vault/entry`/`agent-alice` 保留。
3. **连字展开绕帽**：200 个连字字符在原始帽内判定，
   NFKC 展开成 400 字符 id/工具名、256 字符 actor
   （帽 256/256/128）。现展开后仍受帽；100 连字
   展开 200 保留。
4. **垃圾/重复前缀藏 id**：10001 条 `;bad` 藏掉
   alice、10001 条重复 alice 藏掉 bob（agent/claim
   两面）。现廉价形状预筛+原始行缓存去重，判定帽
   只计真判定行（grant-m 同模式）。
5. **实体拼写保护规则丢失**：`delete: den&#121;` 与
   `dele&#116;e: deny` 的 deny 照丢；4096 条垃圾
   deny 行吃光保护帽藏掉真 deny。现保护面实体折叠
   到真词/真操作，垃圾/重复保护行不吃帽；实体
   拼写 auto（`aut&#111;`/实体键 auto）永不放行。
6. **声明填充藏保留操作**：300 条重复 `x` 或 300 条
   不同填充声明吃光文本帽，`payment` 声明被藏、
   保留操作降级。现声明文本去重+有界扫描放宽
   （1024 文本/4096 行）。
7. **实体旗标键第二主张**：evaluation
   `allow&#101;d: false` 与 exact `allowed: true`
   并存照读 allowed。现拒绝整份 evaluation。

## 验证
守卫 `tests/test_permission_check_i_20261228.py` 先红 7
后绿 7；窄回归 permission i/g/e/20261227/20261226+
center+expires 63 passed，consent-k+grant m/l
10 passed，`--noconftest` 高载标注，终态以 CI 为准；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除（仅新增守卫）。

## 残留/部署
存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：含命名实体或
`;|<>?#,` 的 id/actor/名/工具/操作今后拒绝，profile/
policy 名含逗号等分隔符须改写；连字展开超帽拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。
