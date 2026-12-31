# NOTICE-CHECK-D 2026-12-27 声明核查续批 d

范围：声明残留 exact/secret/无界形状；notice 首批/b、license、
supply/sbom、notification-check 已判定面不重做。探针只临时目录
先实证全中。判定仍归唯一权威 `src/common/notice_value.py`
（许可证族委托 `license_value`），生成器
`packaging/third_party_notices.py` 只做表头/收集形状。

## 真缺陷（已修）
- 名称正则交替优先级 bug：`^[A-Za-z0-9]|...$` 让任何字母数字
  开头的串过判定，`a/../../etc`、`a:b`、`a[b]` 照进声明表与
  钉版。现 PEP 508 形状整串判定；CGJ/变体选择符/tag/非字符/
  非 ASCII 空格影子拼写拒绝。
- 未知 AND 条款被宽松邻居掩盖：`MIT AND SomeCustomLicense`、
  `MIT AND Commons-Clause`（连字符漏空格短语）、
  `MIT AND EPL-2.0` 此前全读宽松。现 SPDX 式 AND/OR/WITH
  表达式判定：OR 是选择、AND 每项须已知宽松、WITH 只认已知
  例外、未知/畸形 fail-closed；嵌套
  `MIT AND (GPL OR Apache-2.0)` 正确读可取 Apache。
  限制性短语按分隔符规范化匹配。
- home 垃圾端口/主机标签照骑行：`:99999`/`:0`/`:abc`、
  `example..com`、连字符边缘、下划线主机、NBSP/CGJ 照过。
  现 exact 类型（evil eq 不跑）、端口 1..65535、主机标签
  判定（IP/localhost/尾点保留）。
- 钉版静默跳过：`-r other.txt`、直接引用 `a @ https://...`、
  `a~=1.0` 此前静默丢弃，版本说明仍称一致。现非钉行/
  非 `--hash=` 选项行中止；行内注释与同行 hash 判定剥离；
  extras 逐个判定。
- 表头大小写遮盖：`license-expression: GPL-3.0` 与
  `License-Expression: MIT` 并存时第二行被忽略，`classifier:`
  小写同理。现字段名大小写不敏感归一、重复中止、键形状
  不合法中止、classifier 前缀/别名大小写不敏感。
- copyright 行遮盖：`License: Copyright ..., licensed under
  GPL-3.0`  与 MIT classifier 并存 时整行被丢。现 copyright
  行自身声明限制性条款时保留判定（纯 copyright /
  all-rights-reserved 行仍可忽略）。
- 模板占位符注入：许可证声明 `{{RESTRICTIVE_STATEMENT}}`
  会在表格插入后被二次替换展开。现单元格拒绝 `{{`/`}}` 与
  `<>[]` markdown 注入形状（home 的 IPv6 方括号走 judged_home
  单独判定，不误杀）。
- 无界物化：site-packages / licenses 条目先整表排序物化后
  才查上限。现 islice 有界扫描后排序。
- 直接文件加载崩溃：`notice_value.py` 被直接加载时相对导入
  `license_value` 内的 `session_value` 相对导入裸崩。现回落
  `src.common` 包导入，无包可达时 fail-closed 不崩。

## 验证
- 守卫 `tests/test_notice_check_d_guard.py` 先红 5 后绿 5；
  窄回归守卫 + notice 首批/b 14 passed（`--noconftest` 高载
  标注，终态以 CI 为准）；license 守卫 7 passed / 1 红为
  稀疏树缺根 `oss-registry.yaml`（基线同红），license-b
  守卫稀疏树缺 scripts 无法收集（既有环境）。
- 真实 tools-venv 158 dist-info collect 命中与修前一致
  （10 个真限制性/未知），合法 AND 表达式不误杀。
- ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
  tests 零删除。

## 残留 / 未验
存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机 payload、真账号。
