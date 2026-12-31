# DESKTOP-CHECK-B 20261227 桌面残留面核查

范围：桌面残留面——window_icon / stop_log / _platform 三双引擎
适配 verdict 回填 + stop-log 输入形状 + diagnostics_dir 环境面；
probe（desktop-check）、shortcut/icon/tray/stop、适配信封
（window-check）已判定面未重做，探针只临时目录先实证全中。
判定唯一权威 `src/common/desktop_value.py`，TS 核不动。

## 真缺陷与修复

1. **window_icon verdict 回填未判定**：`index=-1` 回绕最后一个
   候选、`999` 崩、bool 照收、额外 secret 键骑行、非 dict
   verdict 崩、raise_probe 无异常 TypeError；假 `uri` 造
   `data:image/png;base64,None`；假 apply `true` 无图标报成功。
   现只认 TS 对 staged facts 的精确 verdict，垃圾中性拒绝。
2. **stop_log verdict 回填未判定**：容器 graceful 崩、标签与
   facts 不一致照拼行、append `true` 在 OSError 时假报已写、
   `false` 在写成时假报失败。现精确对账。
3. **_platform verdict 回填未判定**：POSIX 假 `probe_flag`、
   nt 假 `return_zero`、raise_probe 无异常、非 dict 崩、容器
   CREATE_NO_WINDOW 原样作 creationflags 返回。现精确对账 +
   flag exact 有界 int。
4. **stop-log 输入形状**：容器 source repr（含 secret）进日志、
   换行 source 伪造日志行、十万字 source、`graceful="false"`
   读 True、bool/负/浮点 pid、inf/nan `at` 崩。现 source
   单 token 有界、pid exact（旧数字串保留）、flag exact
   bool/旧 int 0-1、at 有限有界，垃圾读 unknown/现在。
5. **diagnostics_dir 环境面**：换行/控制/相对/五千字 override
   原样作诊断包落点。现有界绝对路径判定（`~` 展开），垃圾
   回默认目录，LOCALAPPDATA 同判。

## 验证

守卫 `tests/test_desktop_check_b_20261227.py` 先红 6 后绿
6 passed；窄回归守卫+desktop-check+window-check **21 passed**
（`--noconftest` 高载标注，终态以 CI 为准；全量 conftest
组合高载 OOM 未终态）；合法真 TS oneshot 八面 verdict 全通
判定；ruff F,E9 净；premerge 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
