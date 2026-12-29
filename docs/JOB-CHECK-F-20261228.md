# JOB-CHECK-F 20261228

作业残留新形状核查；job 首批/b/c/d/e 已判定面未重做，探针只
临时目录先实证全中。判定仍归唯一权威 `src/common/job_value.py`
（解码委托 protocol、secret 委托 redaction），不另立副本。
24 家嘲讽常开到变态真狠，本批还账点：编码状态丢终态保护、
快照 secret 行照提交、考试垃圾 phase 照骑、节省账 QP light 藏掉。

## 真缺陷与修复
1. **编码状态/通道词表幻影**：`succ&#101;eded`/`%73ucceeded`/
   `=73ucceeded` 读 unknown，存量终态作业被第二条记录降级
   running；`op&#101;nai` 读无通道与已核实名并存。现解码
   （实体/百分/转义/QP）读真词，垃圾仍拒绝/unknown。
2. **变体尾标/圆点身份**：`openai。`/`openai•`/`alice•bob`
   照作第二身份。现拒绝；`llama3:8b`/`gpt-4.1-mini`/café/
   `AT&T` 保留。全角/编码 `ｓtub`/`st&#117;b` 桩名读无桩标，
   现同判桩标。
3. **快照 jsonl 内容**：非 JSON 行、secret 行、重复行、重复键
   照提交给通道当训练数据。现每行须 messages 对象形状、
   无 secret、不重复；旧夹具假 jsonl 配套真值。
4. **考试 phase/limit/category 与 QP 重复**：垃圾 phase/limit/
   category 旁 passed 照骑证据，`alpha?` 与 `=61lpha?` 算
   两题。现 phase 须 S3-4、limit 须界内且不小于 total、
   category 须真类别、QP 拼写同一题；编码 evaluated 读真词。
5. **节省账 QP/变体 light**：`l=69ght`/`light。` 行藏掉节省账。
   现解码+变体尾标同判 light。

## 验证
守卫 `tests/test_job_check_f_20261228.py` 先红 5 后绿 5；
窄回归 job 首批/b/c/d/e/f + training + exam-b/c/d +
distill_finetune 76 passed/1 红（首批假 jsonl 夹具，配套真值
后单跑绿，`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：编码状态/通道今后读真词，变体尾标
身份、非 messages/secret/重复 jsonl、垃圾 phase/limit/category
今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真付费通道。
