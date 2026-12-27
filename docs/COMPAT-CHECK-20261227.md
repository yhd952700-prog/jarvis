# COMPAT-CHECK 2026-12-27

兼容残留面核查：启动门禁 / 回滚评估 / 改名兼容 / 兼容矩阵。
version-check（版本比较/声明）、upgrade a/b/c、api 已覆盖面不重做。
判定唯一权威 `src/common/compat_value.py`（版本委托 version_value、
文本委托 sanitize_value、敏感映射委托 upgrade_value.clean_mapping）。

## 真缺陷与修复（探针先实证）

1. **启动门禁 fail-open**：`check_startup_compat` 遇垃圾/容器
   app_version 时 InvalidVersion 直接 return None 放行。现版本判定，
   读不懂即拒绝说明，数据目录垃圾同样拒绝。
2. **回滚评估入口强转/回吐**：target_schema bool/float/字符串
   int() 强转、NaN 裸崩，target_version 容器 repr 进报告，
   data_dir/backup_dir 容器裸 TypeError。现全判定，垃圾人话
   ValueError 不回吐。
3. **finding/report 直构**：level 字符串 to_dict 崩、files 裸串
   逐字拆、data 敏感键骑行、findings 裸串崩、schema 容器原样
   回吐。现 __post_init__ 判定（level 枚举或精确值、files 裸串
   一个文件、data 清洗）；apply 报告垃圾 DataCompatError。
4. **改名兼容入口**：get_env 容器名崩/容器 default 骑行、
   resolve_config_key 非映射/容器键崩、目录 str 崩、
   legacy_home_subdir `../` 穿越出旧目录。现全判定，垃圾读
   default 或人话 ValueError，子段只认单段名。
5. **兼容矩阵**：行文本容器 validate 崩、rows 裸串崩、status
   字符串 render 崩、component/note 管道换行伪造 markdown 行列。
   现行直构判定、rows 形状判定、渲染单元转义；note/evidence
   空串仍留 validate 报 lacks（既有契约）。

## 验证

守卫先红 6 后绿 6；回归 rollback-compat + legacy-env +
dual-compat-matrix + migration-compat 合计 42 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只跳过/拒绝不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
