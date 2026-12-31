# GDPR-CHECK-K 2026-12-28

范围：GDPR 残留同义词命名空间存量身份、标注 PII/
同义词 secret/leet 身份与文本、PII/bank/pin details
键、标注类别报告；gdpr 首批/b/c/d/f/g/i/j（e/h 停线）、
privacy/compliance/consent/grant 已判定面未重做，探针
只临时目录先实证全中。判定仍归唯一权威
`src/common/compliance_value.py`（标注委托 grant 再委托
mascot/profile、PII 键委托 redaction、明文字段委托
privacy），不另立副本。24 家嘲讽按 Hughes 令常开到
变态真狠，本批还账点：同义词命名空间存量擦不掉、
标注 PII 照骑身份/details。

## 真缺陷与修复

1. **同义词命名空间存量擦不掉、照注册**：
   `account:`/`person:`/`identity:`/`contact:`/
   `operator:`/`sender:`/`author:`/`creator:`/
   `approver:`/`reviewer:`/`manager:`/`leader:`/
   `staff:`/`worker:`/`guest:`/`viewer:`/`assistant:alice`
   存量行访问/擦除 alice 全 miss 且可注册第二身份，
   非 ASCII 分隔 `human`+CJK+`alice`/`role`+emoji+`alice`
   存量解析到无人。现命名空间头表补同义词集、非 ASCII
   分隔头解析到裸名，身份面同判拒绝；read:docs/
   llama3:8b/café/裸邮箱保留。
2. **标注 PII/同义词 secret/leet 照骑身份/文本**：
   身份证号标注值/`magic_link-<值>`/`invite_code-<值>`/
   `bank_account-<digits>`/`credit-score-750`/
   `passw0rd`/`s3cret`/`t0ken` 照作数据主体/id/文本，
   `my pin is 1234`/信用分带值照骑正文。现标注判定
   委托 grant 权威拒绝，空格正文逐 token 窗口判定
   （PCI 标题 policy 长散文保留，窄回归抓出配套修正）；
   password manager/token count/bank account explained/
   裸主题词/裸邮箱保留。
3. **PII/bank/pin details 键与标注值照骑**：
   `voter_id`/`credit_score`/`alarm_code`/
   `bank_account`/`pin_code`/`ssh_key` 键（含嵌套）
   照骑 details/text-dict，标注值照骑 details。现
   PII 键委托 redaction 剥离（name/username/
   employee_id 已知展示键保留，auth/avatar 先例），
   bank/pin 标签集同剥离，标注值按 secret 契约
   单 token 读 None、散文整键丢弃；name/author/
   token_count 保留。
4. **标注类别照报告**：身份证号标注类别照作擦除
   报告类别名。现类别报告拒绝标注拼写；scope
   选择器仍可选中存量类别擦除（secret 选择器先例，
   永不按名报告）。

## 验证

守卫 `tests/test_gdpr_check_k_20261228.py` 先红 4 后绿
4 passed；窄回归 gdpr 首批–d+f+g+i+j+k 与 compliance
b/c/d/g（`--noconftest` 高载标注，终态以 CI 为准；
首跑 j 批孤影子键 1 红与 compliance-b PCI 标题 1 红
均为本批配套修正后复绿）；ruff F,E9 净；premerge
脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面解析合并/清洗不回写不删（Hughes
已批删，须备份+清单+CI 绿轮，本线未删数据）。部署
注意：同义词/非 ASCII 分隔存量行今后按裸名访问擦除，
标注拼写今后拒绝/剥离，PII/bank/pin 键今后剥离。
如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
