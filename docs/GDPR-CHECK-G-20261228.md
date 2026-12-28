# GDPR-CHECK-G 2026-12-28

范围：GDPR 残留包裹/边缘第二身份 / 编码包裹风险词 /
标点编码拆分 secret / 垃圾前缀藏行 / 影子重复键；
gdpr 首批/b/c/d/f（e 停线未开工）、privacy/compliance/
consent 已判定面未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/compliance_value.py`
（形状/边缘委托 principal 权威，拆分 secret 委托 grant
权威，影子折叠委托 principal），本地弱分隔表删除，
不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠，
本批还账点：加个括号就擦不掉、编码风险藏义务。

## 真缺陷与修复

1. **包裹/边缘第二身份照骑数据主体面**：`(alice)` /
   `[alice]` / `.alice` / `-alice` / `alice,` / `a..b`
   注册的数据，`alice` 访问看不见、擦除擦不掉，而
   principal 面早已拒绝。现 identity/id 委托 principal
   形状+边缘判定拒绝；存量包裹/实体/百分行
   (`(alice)`/`&#97;lice`/`%61lice`/`(agent:alice)`)
   经 stored key 解析同人，access 可见、erase 真删。
   邮箱/café/中文/空格名/`llama3:8b`/`A.5.1` 保留。
2. **编码/包裹风险词藏义务**：`h&#105;gh` / `%68igh` /
   `(high)` / `.high` 评估读 medium/None，篡改行同形
   藏 pending 通知。现 shadow word 解码（实体/百分/
   转义有界）+ 剥边缘标点读真等级，垃圾仍 None/medium。
3. **标点/编码拆分 secret 照骑正文/details**：
   `s,k-` / `s(k-` / `s#k-` / `&#115;k-` / `%73k-` /
   `\u0073k-` 绕本地弱分隔表。现委托 grant 拆分
   secret 权威，本地弱表删除；长文重叠窗口扫描，
   旧 10000 token 帽后 secret 同判。
   `docs/guide: intro`/`rock & roll`/`100% coverage`/
   版本号/`gpt-4.1` 保留。
4. **垃圾前缀藏行**：str/enum 列表 300 垃圾藏真项、
   store 10001 垃圾行藏真行、scope 重复前缀藏后项、
   user_data 10001 垃圾键藏 alice、consent 垃圾行藏
   撤回行。现有界扫描 100000 收集判定行至原输出帽。
5. **影子类别/重复键**：stock `(profile)` 类别
   scope=["profile"] 擦不掉；text dict `name`/`Name`
   双呈现一字段。现 scope 规范化包裹/编码拼写，
   category 报告同规范且 secret 不骑；text dict
   影子折叠重复整份拒绝。

## 验证

守卫 `tests/test_gdpr_check_g_20261228.py` 先红 5 后绿
5 passed；窄回归 gdpr 首批–d+f+g 32 passed、
compliance 四批 25 passed、consent 七批 69 passed、
hipaa-b 5 passed（`--noconftest` 高载标注，终态以
CI 为准；hipaa/iso/pci/soc 全批高载超时未完，不冒充
通过）；ruff F,E9 净；premerge 脚本不在稀疏树未跑
如实；tests 零删除。

残留：存量坏行读面解析合并/清洗不回写不删（Hughes
已批删，须备份+清单+CI 绿轮，本线未删数据）。
部署注意：包裹/边缘数据主体身份与 compliance id
今后拒绝注册/提交，存量此类行按裸名访问/擦除；
编码/包裹风险拼写今后读真等级。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
