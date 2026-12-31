# MODEL-CHECK-G 20261228
范围：model 残留影子/保留/一致性形状；a–f 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/model_value.py`。
真缺陷与修复：
1. status_or_none 影子拼写（disabled+ZWSP/DISABLED/NBSP）读 None，与 or_active 折叠不一致，get_by_status/update_status 与路由分歧。现共用 _folded_status，垃圾仍 None。
2. 保留拼写 null/none/undefined/n/a/__unassigned__/global_legacy/role:/principal: 照作 model/owner 身份。现 _identity 拒绝；openai/gpt-4、llama3:8b、café 保留，自由文本/标签普通词保留。
3. benchmarks -0.0 骑行、天价分 1e308 永久赢 best-model。现 -0.0 归一、分数上限 1e12。
4. 全角数字时间戳读 None 与其他字段折叠不一致。现 NFKC 折叠，裸日期仍拒。
5. params 嵌套 -0.0 第二零。现判定后归一。
验证：守卫 tests/test_model_check_g_20261228.py 先红5后绿5；窄回归见 journal（--noconftest 高载标注，终态以 CI 为准）；tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：保留拼写 model/owner 今后拒绝，影子 status 读真状态。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 provider。
