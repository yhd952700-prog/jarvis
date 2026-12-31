# PROMPT-CHECK 2026-12-27

提示词残留面核查：few-shot 注入（distill）、工具提示段
（kernel_tools build_tool_prompt/参数提示）、技能块应用与
disabled_skills 读取（skill_prompt）。render/governance/agent
已判定面未重做，探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/prompt_value.py`）

1. **few-shot 假启用/容器骑行**：`used="false"` 照注入、
   容器 context repr（含 secret）进 system prompt、非 dict
   block 崩。现只认真 True + 有界真文本，垃圾不注入不崩。
2. **工具提示伪造行**：工具名换行伪造额外工具行、容器
   description repr 骑行、裸串 tools 崩、裸串 required 逐字
   标记参数。现单行判定、裸串读无工具、required 只认序列。
3. **技能块非文本**：apply_skill_block 容器 prompt 原样返回、
   disabled_skills 容器项 str() 骑行、异常原文进日志/omitted。
   现判定文本、容器项丢弃、错误只留类型名。

## 验证

守卫 `tests/test_prompt_check_20261227.py` 6 passed；
回归 distill-fewshot/skill-prompt/tool-prompt/render 守卫
22 passed，13 红为 sparse 树缺 sidecar 入口既有环境
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、真模型注入。
