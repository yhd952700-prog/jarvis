# INSTALL-CHECK 2026-12-26（install-check）

范围：技能包安装执行层残留面 `src/gateway/skill_install.py`。
manifest/upgrade/release 已覆盖面不重做；条目路径/后缀/限额判定
仍归 TS skill-package 核心唯一权威，本批只判 Python 执行层形状，
新唯一权威 `src/common/install_value.py`。

## 探针实证缺陷与修复
1. 容器 skill_id 被 `str()` 成字面目录名 `['x']`，commit 真尝试
   改名落盘；容器 rel 同样骑 `_guarded`。现 `install_text` 判定，
   垃圾标识拒绝、installed_dir/uninstall 读空/False 不落盘。
2. `overwrite="false"` 真值覆盖旧包。现只有真 True 覆盖。
3. 垃圾哈希表（list/ int digest/容器 rel）哈希其 repr。现
   `install_hashes` 判定 rel 真文本 + digest 64 位小写 hex。
4. 容器 origin/format/main/hint 骑 `StagedPackage` 进
   `manifest_name` repr。现构造判定（origin/hint 可空文本）。
5. finalize entrypoints 裸串/条目非 dict/script 容器迟崩或
   `str()` 骑行。现 `install_entrypoints` 先判定，合法条目仍
   原地绑 `script_sha256`（调用方契约不变）。
6. stage_path/stage_directory 容器路径裸 `TypeError`；
   stage_upload str data/容器 filename 迟崩。现判定后
   `SkillInstallError` 人话拒绝；read_installed_files 错误不回吐
   容器 repr（敏感字段不泄）。

## 验证
- 守卫 `tests/test_install_check_guards.py` 先红 6 后绿 6；
  + path-guard 2 = 8 passed（`--noconftest` 高载标注）。
- 回归 dual-skill-package/skills-sweep2/installer-hash/manifest-b：
  20 passed、18 failed，红均为稀疏树缺 Go 引擎二进制/sidecar 的
  既有环境问题（fail-closed 报错），非本批改动面，待 CI 终态。
- ruff F,E9 改动文件净。

残留：存量坏行不回写（删数据待 Hughes 批）；真技能包安装全流程
待 CI/常驻。未验：CI 终态、全量 conftest、Windows 真机安装。
