# NOTICE-CHECK-B 2026-12-27 声明核查续批

范围：`packaging/third_party_notices.py` 生成器判定残留面（首批模板/
随包并集、license-check-b、supply/sbom 已判定面不重做）。探针只
临时目录先实证全中。判定唯一权威新增 `src/common/notice_value.py`
（许可证族委托 `license_value`，落盘委托 `atomic_write`）。

## 真缺陷（已修）
- 限制性子串表漏 plain `GPL`、`GNU General Public License`、`BSL`、
  `Elastic License 2.0`、`CC BY-NC`、`Proprietary`、`NOASSERTION`、
  `Unknown`、`EUPL`/`CDDL`，全部读宽松照过。现 token 族判定 +
  OR 分支（`MIT OR GPL` 可取 MIT，`MIT AND GPL` 中止）+ 未知
  fail-closed；MPL 仍放行（certifi/orjson 顶层登记口径），
  PSFL/Expat 别名认，qrcode 旧 `Other/Proprietary License`
  classifier 在有真实声明时不作声明、单独出现仍中止。
- 名为 `jarvis` 的第三方包被跳过隐形、无 METADATA 的 dist-info
  静默跳过、egg-info 包完全不可见、同名重复 dist-info 双行照列。
  现只跳本产品唯一名 `jarvis-ai-os`，其余缺失/重复/egg-info
  fail-closed；名称/版本 exact 形状判定，METADATA 有界严格 UTF-8。
- 重复 `License-Expression` 首行胜遮盖第二行、长 `License` 字段
  回落 classifier 遮盖正文、多 classifier 只看首个。现重复单值
  字段中止，全部声明来源（表达式/License/classifiers）逐个判定。
- 名称/版本续行注入伪造表格行与章节、来源链接带凭据/fragment
  照骑行、Project-URL 标签子串冒充 homepage。现单元格 exact
  判定（换行/竖线/反引号/secret 形拒绝），home 只认 exact 标签 +
  无凭据 http(s) URL。
- 空许可证文件与界外符号链接文本计「已验证」；必需许可证全
  symlink 同一垃圾文件照过校验。现只认真实非空文件、必需文本
  拒 symlink 且 inode 不得重复；`build_release` 同口径委托。
- requirements 钉版续行反斜杠未剥（版本恒不一致）、重复钉后者
  胜、文件缺失假报「一致」。现 `judged_pins` 判定，缺失/冲突中止。
- 写声明跟随 symlink 覆盖目标；`--check` 无界读且回吐差异行
  原文；模板缺第 3 节裸 IndexError。现 atomic_write 整体替换、
  有界读只报行号、缺节中性中止。

## 验证
- 守卫 `tests/test_notice_check_b_guard.py` 先红后绿 6 passed。
- 窄回归守卫 + 首批 notice 守卫 + 双引擎第 8 节 10 passed
  （`--noconftest` 高载标注，终态以 CI 为准）；license 守卫因
  稀疏树缺 scripts/ 未跑，如实。
- 真实 tools-venv 158 个 dist-info collect：限制性命中均为真
  LGPL/GPL/UNKNOWN/无声明包，PSFL/Expat/qrcode 误报已修。
- ruff F,E9 净。存量坏行不回写不删。

## 未验
CI 终态、全量 conftest、常驻旧树、Windows 真机 payload 实装、
真账号。无声明/UNKNOWN 的随包包此后会中止构建，须补声明或
登记 override 后再出包。
