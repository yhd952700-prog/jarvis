# COMPLIANCE-CHECK-C 2026-12-27

范围：合规残留 exact/secret/无界形状。compliance 首批
（GDPR/SOC2/ISO）、b（HIPAA/PCI）、gdpr a/b 已判定面未重做；（HUMAN DECISION REQUIRED：未认证，非合规声明）
残留是 registry + 旧 compliance_* 判定函数仍走 isinstance
memory_value 判定。

真缺陷（探针只临时目录实证）：
1. evil str strip() 造 gdpr 框架/secret 标题照收；secret/bidi/
   巨型标题、owner、证据 location/collected_by 原样骑行。
2. evil list control_ids、evil dict text_dict、evil-eq optional
   空串、巨 int epoch OverflowError、evil limit/priority。
3. 篡改行 evil-eq status/severity 在报告计 open/critical；
   同一控件挂第二键重复计数；evil dict store 造行。
4. list_controls evil-eq framework/category 过滤全匹配；
   _frameworks 篡改 "false" 读 active 并进报告。
5. mapped_controls evil list；篡改 secret title/description
   骑行进 identify_gaps 描述/整改步。
6. activity log 无界、evil list 篡改照呈现。

修复：旧 compliance_* 函数全部委托 compliance_value exact
唯一权威（删 memory_value 第二判定）；registry 读面只认
exact store/身份对账行/存储字段，过滤 exact 判定，框架
active 只认 exact True，gap 文本中性化，activity log
exact list/dict 封顶 10000。存量坏行读面清洗不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮）。

验证：守卫先红 6 后绿 6；窄回归守卫+compliance 首批/b+
gdpr a/b+evidence-c+hipaa/pci/soc/iso 59 passed/1 红
（str-enum eq 误计 implemented，修 valid_enum_member 后
evidence-c+守卫+inventory 17 passed）；security-compliance
Registry 子集 7 passed（--noconftest 高载标注，终态 CI）；
ruff F,E9 净；tests 零删除。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
