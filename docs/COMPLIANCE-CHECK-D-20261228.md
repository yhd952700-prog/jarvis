# COMPLIANCE-CHECK-D 2026-12-28

范围：合规残留影子/隐形/命名空间/一致性形状。compliance
首批（GDPR/SOC2/ISO）、b（HIPAA/PCI）（HUMAN DECISION REQUIRED：未认证，非合规声明）、c（registry exact/
secret/无界）、gdpr a–f 已判定面未重做；探针只临时目录
先实证全中。判定仍归唯一权威
`src/common/compliance_value.py`，影子折叠委托
principal-names、保留委托 approval、组件委托 path，
不另立副本。

真缺陷与修复：
1. 数据主体身份 Windows 别名照骑：CON/con.txt/nul/COM1/
   alice./斜杠穿越照作 identity 与裸身份并存（id 面早拒）。
   现组件判定拒绝；邮箱/空格名/café/中文/llama3:8b 保留。
2. 同形风险/优先级词读垃圾：西里尔 і 的 "hіgh" 读
   medium/None 藏待办，全角拼写却读真值。现影子折叠
   读真等级。
3. 影子枚举拼写读未答：全角/隐形/大写 implemented 读
   None。现认出影子拼写读真成员，垃圾仍 None。
4. 远期 epoch 照呈现：9999 年证据时间戳过判定。现
   2100 上限（全仓惯例），超限拒绝。
5. details 影子键双骑：全角重复键双呈现、"null" 保留
   键、包围标记/私用区键照骑（text-dict 面早拒）。现
   整份拒绝；正文包围标记/私用区/未分配码点同拒。
6. 存量包围标记命名空间行不解析：agent+包围标记:alice
   删除时漏网。现剥影子标记后解析为同一人。

验证：守卫 `tests/test_compliance_check_d_20261228.py`
先红 7 后绿 7；窄回归 compliance 首批/b/c/d 25 passed、
gdpr a–d/f + d 守卫 34 passed、iso/pci/soc 首批 17
passed（`--noconftest` 高载标注，终态以 CI 为准；
hipaa 首批 unauthorized 例基线同挂、高载超时，非本批，
hipaa 其余例点过未跑完如实）；ruff F,E9 净；premerge
脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：别名
身份、影子重复 details 键、2100 后 epoch 今后拒绝；
影子风险/枚举拼写今后读真值。
未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。
