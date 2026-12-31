# PRUNE-CHECK 2026-12-27

清理残留面核查（续旧线未完成批）。守卫
`tests/test_prune_check_20261227.py` 先红 12 后绿 12（只临时目录）。
判定唯一权威 `src/common/prune_value.py`，严格 JSON 委托
`atomic_value.strict_json_loads`，不另立副本。

## 真缺陷与修复

1. **stamp 临时名符号链接覆写**：`temp_sweep._write_stamp` 可预测
   `{path}.{pid}.tmp` + `open("w")` 跟随预置链接覆写目录外文件。
   现 `mkstemp` 不可预测独占创建后 replace。
2. **stamp 重复键伪造新鲜**：`_read_stamp` 无界 `json.load`，
   重复 `swept_at` 后者胜跳过整轮清扫。现
   `read_bounded_json_dict` 有界（64KiB）不跟链接严格解析；
   `temp_dir` exact 文本判定。
3. **取证沙箱深层新鲜不可见**：`_newest_mtime_bounded` 4 层处
   静默截断不置 truncated，深层刚写文件不计最新 mtime，活跃
   沙箱可被当过期删。现深度 32 + 超深置 truncated（保留）。
4. **取证指纹/持密链接冒充**：`data/master.key` 符号链接算
   指纹、持密文件链接会对目标收紧 ACL。现指纹与收紧只认
   普通文件（lstat 不跟链接）。
5. **白名单版本 prune 删外国文件**：`_prune_versions` 删任意
   `*.json`、未来时间戳假版本占位挤掉真版本、版本目录符号
   链接时删目标目录。现只 prune 自有过去时间戳普通文件，
   链接目录整面 no-op（list_versions 同判）。
6. **goal 临时负年龄删唯一恢复副本**：`_cleanup_goal_temps`
   负数 cutoff 落未来、容器/NaN/bool 裸崩或误判。现
   `judged_older_than` 垃圾回落 1 小时默认；只删普通文件。
7. **goal 恢复读链接/重复键副本**：`_goal_tmp_candidates` 不
   排除符号链接/目录，恢复无界 `json.load` 读目录外 JSON。
   现候选只认普通文件，恢复有界（16MiB）不跟链接严格解析。
8. **桌面清理垃圾 root 崩/链接锁**：`cleanup_instance_files`
   垃圾 root 裸崩、符号链接锁被 unlink。现 root 判定
   （str/Path 具体类）垃圾中性未清理，链接/非普通文件保留。

## 验证

- 守卫先红 12 后绿 12 passed（`--noconftest` 高载标注）。
- 窄回归 temp_sweep + allowlist-check + host-check-c +
  startup-check + desktop residue：57 passed / 2 skipped /
  1 红（PosixPath 判定初版误拒，修后该套复绿 22 passed）。
- ruff F,E9 净；premerge 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机 ACL/锁、真账号。
