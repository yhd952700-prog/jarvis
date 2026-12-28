# JOB-CHECK-B 2026-12-28（作业核查续批）

范围：作业残留命名空间/保留/别名身份、影子/拆分 secret
文本、-0.0/未来时间、考试判定造假；job-check 首批已判定
面未重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/job_value.py`（新增 job_id_or_none/
job_identity_or_none，影子/secret 委托 catalog/grant/session
权威，命名空间委托 principal、Windows 茎委托 path，不另立
副本）。24 家嘲讽常开，本批还账点：作业身份换个拼写就是
第二个、考试没过也能登记上岗。

## 真缺陷与修复
1. **作业 id 第二身份**：`agent:job-1`/`human/job-1`/
   `agent.job-1`/`null`/`global_legacy`/`CON`/`con.txt`/
   尾点/ADS/编码/PUA/secret 照骑与裸名并存。现拒绝；
   全角折叠为一 id，café/`llama3:8b` 保留。存储 get、
   提交回 id、轮询同判。
2. **身份文本影子/secret**：channel/base_model/version/
   sha/output_model 的命名空间/保留/Windows 别名、PUA/
   bidi、exact 与分隔拆分 secret 照落库，存量行读面拆分
   secret 原样上屏。现写面拒绝、读面清洗；快照/通道名/
   登记模型/model_id 同判；reason/message 自由文本
   secret/影子拒绝、中文散文保留。
3. **-0.0 与未来时间**：费用/时间/通过率 -0.0 原样保留，
   created_at 未来十年照落库读新鲜。现 -0.0 归一正零，
   未来时间（>now+300s 时钟偏差）写面拒绝、读面读 0。
4. **考试判定造假**：passed=True 但学生通过率 0.10、
   老师 0.99 照登记上岗。现判定须与自家数字一致
   （学生 ≥0.80 且不低于老师 −0.10，成文达标线），
   不一致拒绝登记零调用。
5. **桩通道回归**：价格权威拒零价后桩通道估算读未知、
   桩提交被拒（首批守卫抓到）。现真桩+精确零价估算
   真零，真通道零价仍读未知不读免费。

## 验证
守卫 `tests/test_job_check_b_20261228.py` 先红 5 后绿 5；
窄回归 job a/b+poll+estimate+distill 全绿（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

## 残留
存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：命名空间/别名作业
id 与身份文本、未来 created_at 今后拒绝，存量此类行读面
丢弃/清洗。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真付费通道（红线未开）。
