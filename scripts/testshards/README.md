# 全量 pytest 分片方案（Phase 4 testshard 线）

基底 `f876f3fa` 全量 `--collect-only`：**11,672 个测试**（另 3 个文件采集中断，
见 S0），采集耗时 313s。单进程全量跑在本机（约 1.5 核共享、R1 常驻负载）不现实，
故拆 10 片、每片独立进程跑绿；`run_all.sh` 一键跑全片、可断点续跑。

| 分片 | 内容 | 测试数 |
|------|------|--------|
| S0 | PIL 采集中断 3 文件（既存失败 #1 证据，预期 exit 2） | 0（采集中断） |
| S1 | tests/ai | 1222 |
| S2 | tests/kernels | 1540 |
| S3 | tests/gateway + tests/security | 1251 |
| S4 | tests/tasks + knowledge + distribution + scripts | 926 |
| S5 | 其余 24 个小目录 | 694 |
| S6 | tests/test_*.py 根文件 A–gateway_health | 1530 |
| S7 | tests/test_*.py 根文件 gateway_logging–orm | 1510 |
| S8 | tests/test_*.py 根文件 orphan–shelf | 1556 |
| S9 | tests/test_*.py 根文件 single_instance–x_tools | 1443 |
| 合计 | | 11,672 |

- 每片：`TMPDIR=/tmp pytest <清单> -q -p no:cacheprovider -n 2 --basetemp=/dev/shm/testshard-pytest`
  （xdist 两 worker；S3 实测网关导出测试单会话写 144M+ 大库，/tmp 512M 会满；
  磁盘 basetemp 实测慢约 3 倍，故 pytest tmp 根指到 800M 空闲 tmpfs `/dev/shm`；
  `/tmp/pytest-of-root` 为多线共享，绝不 `rm /tmp/pytest-*`，只清自己的 basetemp）。
- 隔离：每片跑完核 `git status` 干净、无 `plugins/registry_index.json` 残留
  （该文件为 gitignore 的已知测试副作用产物，跑完即无）。
- 既存失败（只登记、不修）：S0 的 PIL 采集中断；S6 的 PIL 未声明门
  `test_gate_reports_no_undeclared_dependency_in_src` 与 TestRefIntegrity 行号漂移；
  S3 的 egress 未登记主机 5 个；S4 的 overlay 单测（待协调员裁定，见 NOTES §2）；
  `scripts/check_docs_ui_terms.py` 77 项禁用词「贾维斯」不在 pytest 内，单独跑脚本登记。
- 状态：`$TESTSHARD_LOG_DIR/status.tsv`（默认证据目录 testshard-logs/）；已 PASS/
  EXPECTED 的分片默认跳过，`--force` 重跑。
