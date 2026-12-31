# DISCOVERY-CHECK-F 20261227

范围：发现核查残留影子/隐形/一致性形状。discovery a-e、pkce-c
discovery 声明键已判定面未重做；探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/discovery_value.py`，影子折叠委托
`principal_names.shadow_fold_text`，secret 形状委托
`session_value.secret_shaped_text`，不新建第二表。

## 真缺陷与修复
1. 全角影子身份：全角 protocol/display/model/method 是规范身份
   旁的第二身份，methods 双行。现 NFKC 同一身份去重。
2. 混排同形/隐形填充：西里尔同形 protocol/model/method、盲文
   空白/Hangul 填充/对象替换后缀照存。现混排同形与填充拒绝；
   纯非拉丁名（Москва）保留。
3. 无实质/保留冒充：纯标点 `!!!` 照作 protocol/display/model/
   method，`global_legacy`/`role:` 照作 model id。现拒绝，★ 保留。
4. 分隔拆分 secret：`sk-|<token>`、`s.k.-<token>`、`sk_-<token>`
   绕 exact 扫描进 display/model/method。现去分隔/换连字符
   compact 同判，`docs/guide: intro` 良性保留。
5. 上游文本填充插入：盲文空白/Hangul 填充插入的回显 key 原样
   保留。现与零宽同丢，脱敏 exact 匹配可命中。
6. 主机影子/全角数字：同形/零宽/填充拼写的 localhost 读
   public，全角数字垃圾 `９９９...` numeric 判定读 DNS 名而
   host 分类读数字垃圾。现影子 localhost 失败关闭读 private
   （不借 loopback 信任），numeric 判定 NFKC 同折。

配套：discovery-d 守卫一处预期同步——数字垃圾主机已被
base-URL 判定更早拒为 invalid_config（基线同红实证），仍
失败关闭、零发送；tests 零删除。

## 验证
守卫 `tests/test_discovery_check_f_20261227.py` 先红 5 后绿 5；
窄回归 discovery d/e/f+guards+dual-engine+preview 38 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 见 journal。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：全角拼写今后规范化
为同一身份，纯标点/保留名 model id 拒绝，影子 localhost
读 private。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真上游账号。
