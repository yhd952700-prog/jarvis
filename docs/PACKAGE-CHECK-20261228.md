# PACKAGE-CHECK 2026-12-28 打包核查

范围：`src/selfupgrade/package.py` run_package 出包门残留面
（packaging-check build_info/发布门、installer-check、upgrade a–f
已判定面不重做；staging overlay/cleanup 本体是 upgrade-g 探针面，
本批只在 run_package 入口 fail-closed 挡住危险根）。探针只临时
目录先实证全中。判定归唯一权威 `src/common/packaging_value.py`
新增 `judged_version` / `judged_commit_ref` /
`judged_package_request`，`judged_release_build` 版本判定改委托
`judged_version`，不另立副本。24 家嘲讽按 Hughes 令常开到变态
真狠，本批还账点：假值串开真实出包门、version/commit 未判定
骑行、危险 staging 根进 cleanup、符号链接脚本执行界外目标。

## 真缺陷（已修）

- 假值串开门：`dry_run=False, allow_real="false"`（真值串）照过
  真实出包门直达 prepare_staging；`allow_real=1` 同；`dry_run=
  "false"` 反加 -DryRun；`skip_release_page="false"` 照加跳过发布
  页参数。现三旗标 exact bool，非 bool 整份拒绝。
- version 未判定：`../../evil` / `-DryRun` / 换行 / 标注文本照进
  ps1 -Version 参数；且 __main__ 用 version 拼 staging 路径，
  `../../` 穿越后 cleanup_staging 会 rmtree 穿越目标。现
  judged_version exact 有界形状（与 release_build 同一判定）。
- commit 未判定：`--force` 等选项形、`../../HEAD` 照进
  `git worktree add` 的 commit 参数。现 HEAD / 7–40 位 hex /
  普通 ref 名，选项/穿越/reflog/范围拼写拒绝。
- 危险根：staging_root 等于 repo、repo 祖先、repo 内、文件系统
  根照进 prepare_staging（cleanup 整棵删）；out_root 等于/覆盖
  repo 或与 staging 重叠照收。现路径 exact 类型有界判定 +
  重叠判定拒绝（out 在 repo 内如 dist 保留）；staging_root 是
  符号链接拒绝。
- 脚本符号链接：staging 内 package-frozen.ps1 是符号链接时照
  执行界外目标，绕过盖章副本；脚本缺失裸崩。现链接/缺失拒绝
  执行；pwsh 拉起 OSError 读 127 不裸崩。

## 验证

守卫 `tests/test_package_check_guard.py` 先红 4 后绿 5；窄回归
守卫 + packaging-check 守卫 10 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑
如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿
轮，本线未删数据）。部署注意：上述拼写今后拒绝出包，合法
version/commit/分离 staging 照常。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机真出包、真账号。
