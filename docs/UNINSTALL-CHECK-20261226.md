# UNINSTALL-CHECK 2026-12-26（uninstall-check）

范围：卸载残留面（技能包目录卸载、外部插件卸载、技能包
uninstall_package、自升级 uninstall 路径）。install/upgrade/
lifecycle 已覆盖面不重做；新唯一权威
`src/common/uninstall_value.py`（文本判定委托 install_value）。

## 探针实证缺陷与修复
1. `skill_install.uninstall` 跟随符号链接别名删掉兄弟 victim
   目录、留悬空别名还回 True；嵌套 id 删另一技能子目录。现
   单段 id + 词法目标链接/reparse 拒绝，installed_dir 同口径。
2. 外部插件卸载：注册表垃圾行（非 dict/缺 id）崩；install_dir
   容器/缺失在注册表已保存后崩（半卸载）；file/root/界外
   install_dir 假成功（登记删了目标还在）；容器 space_id 被
   str() 成 repr 身份。现整记录+目标先判定，坏则 409 且注册表
   不动；删后残留 409 明说；垃圾行跳过、id 真文本等值、
   space 垃圾读不匹配哨兵。
3. `skill_packages.uninstall_package` 容器 skill_id 崩/
   repr 回吐、容器 principal 骑行。现入口判定有界拒绝，
   name 容器不进文案。
4. 自升级 `uninstall` 容器 install_dir 被 str() 成路径且
   UnsafeTargetError 回吐 repr（含 token）。现 paths._norm
   只认真 str/Path 文本，垃圾有界拒绝不回吐。

## 验证
- 守卫 `tests/test_uninstall_check_guards.py` 先红 10 后绿 10
  （`--noconftest` 高载标注）。
- 回归 install 守卫+external_plugins+skill_packages_v7+
  selfupgrade：33 passed、17 failed、2 skipped；红经 stash
  对照证为稀疏树缺 Go 引擎二进制既有环境问题，非本批面，
  待 CI 终态。
- ruff F,E9 改动文件净（见 journal）。

残留：存量坏行不回写（删数据待 Hughes 批）；真账号/Windows
真机卸载未验。未验：CI 终态、全量 conftest、常驻旧树。
