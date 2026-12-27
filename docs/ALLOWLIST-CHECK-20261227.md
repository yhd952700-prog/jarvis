# ALLOWLIST-CHECK 2026-12-27 白名单核查

范围：主机命令白名单残留面（`src/ai/host_command/allowlist.py` 条目校验/读/写/版本清单/回滚）。host-check-c 已覆盖版本元数据有界、回滚名封顶、主文件 1MiB 读面；shell-check 已覆盖条目字段判定，未重做。探针先实证。判定扩唯一权威 `src/common/shell_value.py`（`is_shell_host_program`），allowlist 委托，不另立名单副本（旧 `_SHELL_HOSTS` 已删）。

## 真缺陷与修复
1. **万能壳/解释器绕锁**：只有裸名 powershell/pwsh/cmd 须锁参数模板，`powershell.exe`/`pwsh.exe`/`bash`/`sh`/`python`/`node`/`wscript`/`mshta`/`rundll32`/`wsl`/`perl`/`ruby` 等无 subcommands/arg_patterns 照样校验通过——一条白名单等于任意代码。现名单归 shell_value 唯一权威，认 .exe/.com/.bat/.cmd/.ps1 后缀与版本化解释器名（python3.12），全须锁模板；锁死模板与普通程序不受影响。
2. **未知字段回吐**：未知键原样进错误（secret 形键名、容器键 repr、五千字键名），错误骑行网关/审计。现只报「条目含未知字段」，零回吐。
3. **坏编码崩读面**：非 UTF-8 白名单文件 `load_allowlist` 裸崩 UnicodeDecodeError（本应损坏 fail-closed 空名单）；回滚坏编码原样抛解码错误。现读面损坏判定、回滚中性「旧版本文件损坏」；payload `version` 垃圾（`"false"`）此前照收，现只认 1（缺省兼容）。
4. **保存备份无界**：现有文件再大也整读整写备份（探针 3MB 垃圾整份留档）。现超 1MiB 跳过备份只记 warning；principal 落盘用判定后规范形（此前带空白原样存 updated_by）。
5. **版本清单文件名回吐**：目录里塞的巨型/secret 形 `.json` 名原样列到设置页。现文件名过有界单行判定才列，垃圾名跳过。

## 验证
守卫 `tests/test_allowlist_check_20261227.py` 先红 5 后绿 5；回归守卫+shell-check+host-check-c **14 passed**（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；网关端点回吐面未在本批重做。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
