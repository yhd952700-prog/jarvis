# JOB-CHECK-C 20261228

作业残留新形状核查。判定仍归唯一权威 `src/common/job_value.py`
（新增 `job_channel_or_none`/`job_sha256_or_none`），不另立副本。
24 家嘲讽常开到变态真狠，本批还账点：假哈希当训练溯源、缺老师分
也能登记上岗、桩模型不带桩标、已成功作业被第二条记录改写。

## 真缺陷与修复
1. 边缘标点/双点/空段/反斜杠身份（`.alice`/`a..b`/`a//b`）照骑；
   现逐段判定，`gpt-4.1-mini`/`meta-llama/Llama-3` 保留。通道大小写
   影子（`OpenAI`/`openai` 两行、核实查不到）现折叠为一。
2. 数据集 sha256 无形状（`abc`/`nothex`）照作 training_data_hash；
   现只认 64 位十六进制，大写折小写，存量垃圾读空。
3. 登记造假：老师通过率缺失默认 0 照登记；桩命名模型配垃圾/False
   is_stub 不带 stub 标签上岗。现老师分必填、is_stub 须 exact bool、
   桩命名须 exact True。
4. 记录覆盖：INSERT OR REPLACE 静默改写已成功作业（状态/桩标/产出/
   通道翻转）。现身份字段不可变、终态不降级、产出不改写、created_at
   保首条；活作业轮询更新仍可记。
5. 轮询崩/降级：channel.poll 抛错崩调用方，unknown 轮询把已成功作业
   降 unknown 并抹产出；evil 通道属性钩子崩 submit。现中性 unknown、
   unknown 不写库、属性安全取。节省账大小写影子/重复 light 行首行胜
   少算，现全行求和、垃圾行读 unknown。

## 验证
守卫 `tests/test_job_check_c_20261228.py` 先红 5 后绿 5；窄回归
job a/b/c + distill_finetune 30 passed / 1 红（稀疏树缺 sidecar
`error_types` 基线，`--noconftest` 高载标注，终态以 CI 为准）；
旧守卫假哈希配套改真哈希形状；ruff F,E9 净；premerge 脚本不在
稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真付费通道。
