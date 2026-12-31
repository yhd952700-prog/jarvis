# DISTILL-CHECK-G 20261228

蒸馏残留新形状；distill a/b/d/e/f、exam a-h、training a-f
已判定面未重做。判定归唯一权威 `src/common/distill_value.py`，
不另立副本。探针只临时目录假值先实证全中。24 家嘲讽按
Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 中文括号包裹/全角分隔 meta 身份照骑：【alice】/《alice》/
   alice：bob/alice／bob 照作 teacher/source 与裸名并存，
   exam/secret/org 面早已拒绝。现拒绝；纯 CJK 标签、café、
   seed:teacher-claude、read:docs、llama3:8b、裸邮箱、带空格
   reason 句保留。
2. 分隔分级词表读未知：top:secret/top,secret/top;secret/
   top|secret/top：secret/top\secret 读未知，敏感行可绕过
   分级判定。现 squash 读真词；non-sensitive/system 仍未知。
3. 反斜杠换拼灌题：alpha\beta 与 alpha beta 各算一题、
   关键词永不命中，email\draft/us\er 同类读未知。现字母
   两侧反斜杠折空格；a+b、小数/版本点保留。

## 验证
守卫 tests/test_distill_check_g_20261228.py 红 3 绿 3；窄回归
distill 首批/b/d/e/f/g + exam-h + training-f 38 passed，
rebase 后 distill-f/g + training-f/g 16 passed（training-g
标注判定误伤 namespace teacher 整行拒绝，配套收窄复绿）
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行只读清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：上述形状今后拒绝/读真词，存量
teacher 包裹标签读面清空。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
