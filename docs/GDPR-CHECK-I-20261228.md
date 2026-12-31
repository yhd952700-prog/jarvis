# GDPR-CHECK-I 2026-12-28

范围：GDPR 残留 QP/变体存量身份与类别 / 注入分隔身份 /
leet/同义词/QP secret / details 影子敏感键 / 填充正文；
gdpr 首批/b/c/d/f/g（e/h 停线）、privacy/compliance/
consent 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/compliance_value.py`
（QP 解码入 shadow、secret 委托 payload/session、明文
字段委托 privacy、影子键委托 catalog、填充委托 path），
不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠，
本批还账点：QP 拼写擦不掉、leet 密码照骑 details。

## 真缺陷与修复

1. **QP/变体存量行擦不掉**：`=61lice` 解析成错人
   `61lice`、`agent=3aalice`/`agent∶alice`/`agent／alice`
   不解析、`=70rofile` 类别 scope=["profile"] 擦不掉，
   而实体/百分拼写早已解析。现 shadow 解码加 QP，
   命名空间分隔补变体冒号/斜杠与注入分隔（仅命名空间
   头），存量行按裸名访问/擦除。
2. **QP 风险/枚举幻影**：`=68igh` 评估读 medium 藏
   pending 通知、`withdr=61wn` 同意读未答。现解码读
   真等级/真成员，垃圾仍 None/medium。
3. **注入分隔身份照骑**：`alice;bob`/`alice,bob`/
   `alice#bob` 注册数据主体，擦 alice 擦不到。现拒绝；
   `Smith, John`/邮箱加号/AT&T/a=b 保留。
4. **leet/同义词/QP secret 照骑正文/details**：
   `p@ssword <v>`/`reset_code=<v>`/`reset_code <v>`/
   `=73k-...` 照骑。现委托 payload/session 权威 +
   同义词标签空格值判定；password manager/token
   count 散文保留。
5. **details/text-dict 影子敏感键**：`p@ssword`/
   `reset_code`/`[password]`/`my password` 键带值照骑，
   `n=61me`/`[name]` 旁 `name` 双呈现。现明文字段键
   剥离/整份拒绝，影子重复委托 catalog 解码键判定；
   token_count/author 保留。
6. **填充字形照骑正文/details**：Khmer/Hangul/braille
   blank/对象替换字形照骑。现委托 path 填充权威拒绝；
   café/普通 emoji 保留。

## 验证

守卫 `tests/test_gdpr_check_i_20261228.py` 先红 5 后绿
5 passed；窄回归 gdpr 首批–d+f+g+i 37 passed、
compliance 首批/c 12 passed、compliance b/d +
privacy-l 17 passed（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑
如实；tests 零删除。

残留：存量坏行读面解析合并/清洗不回写不删（Hughes
已批删，须备份+清单+CI 绿轮，本线未删数据）。部署
注意：注入分隔数据主体身份今后拒绝注册/提交，存量
QP/变体行按裸名访问/擦除，leet/同义词 secret 与
填充正文今后拒绝/剥离。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
