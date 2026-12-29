# CHAIN-CHECK-E 20261228

链核查续批 e：记录键身份/篡改属性/evil 容器/canonical 碰撞残留。
chain 首批/b/c/d 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/chain_value.py` +
`src/common/hash_chain.py`，不另立副本。24 家嘲讽按 Hughes
令常开到变态真狠，本批还账点：影子记录键照验真、篡改属性
崩 verify、canonical 签名碰撞、evil encode 换哈希对象。

## 真缺陷与修复

1. **记录键第二身份**：`alice` 旁全角 alice、`alice ` 尾空格
   双份记录、secret/隐形（bidi）/5000 字巨键照建链并
   verify 真。现 `judged_record_keys` 归 chain 权威：exact
   文本、≤4096、隐形/secret 拒绝、影子/实体解码折叠一身份；
   task-1/café/a/b 保留。
2. **篡改属性崩 verify**：删 `_hash_chain`/`_hash_alg`、记录
   属性名指空、evil `to_dict` 属性抛 secret——verify 崩、
   build 回吐 secret、`persist="false"` 照 save。现属性
   安全读 fail-closed、build 中性 ValueError 不回吐、
   persist 只认 exact True、save 失败恢复旧链。
3. **evil known 容器**：`__contains__` 恒真伪造任意算法、
   known=None 崩判定。现 exact 容器（dict/set/frozenset/
   list/tuple）有界 exact 成员判定。
4. **垃圾 cap / 非字节 memoryview**：cap=-1 呈现近全文、
   cap=2.5 崩、memoryview(int 数组) 重解释成字节哈希。
   现 cap exact int 0..10^7、memoryview 只认字节格式连续。
5. **canonical 碰撞**：`{1:"a"}` 与 `{"1":"a"}` 同 canonical
   字节（签名碰撞）、NaN/Infinity 写非法 JSON、巨 int 崩/
   烧、evil 容器/字符串照骑。现有界 exact JSON 判定，
   非文本键/非 JSON 抛 TypeError（既有契约）、非有限/巨
   int 抛 ValueError；caller-bound default 只许转 exact
   有界文本，合法字节逐字不变。
6. **evil encode**：str 子类 `encode()` 换掉被哈希字节、
   垃圾 errors 名照进。现 exact 文本 + errors 白名单。

## 验证

守卫 `tests/test_chain_check_e_20261228.py` 先红 6 后绿
6 passed；窄回归 chain 首批/b/d/e + delegate b–f/guards +
five17 canonical **62 passed / 4 红**（five17 其余四项稀疏树
缺 sidecar 基线，非本批；canonical 项初红为异常类型契约，
对齐 TypeError 后绿）（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

## 残留

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：影子/secret/隐形/巨记录键今后
拒绝建链、verify 读假；canonical 非文本键/非有限数拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号委派。
