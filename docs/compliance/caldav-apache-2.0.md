# CalDAV 许可证选择记录（草稿，未写入仓库）

状态：建议内容草稿，待 Owner 批准后才可写入
`docs/compliance/caldav-apache-2.0.md`。本记录是工程合规登记，
不是法律意见；不改变上游双许可，不替代法律专业确认，
不改变任何许可证分发材料。

## 许可与选择

- 组件：caldav 3.7.0（uv.lock 精确锁定，calendar 可选 extra；
  wheel SHA-256
  `41d052f535e3f3e733b84cc455b2f62145aa70097eb7e345697fbe451b5e3db7`，
  sdist SHA-256
  `e121600e858e62c3631b9460167a099685f78f4ffda98b1a96e460c7b252fb45`）。
- 上游双许可：GPL-3.0-or-later OR Apache-2.0（wheel METADATA
  `License-Expression: GPL-3.0-or-later OR Apache-2.0` 实查）。
- JARVIS 选择：Apache-2.0。选择依据：pyproject.toml:350 注释
  「caldav 双许可，本项目按 Apache-2.0 使用」及 oss-registry
  登记记录；独立记录文件此前缺失，本草稿为补记建议。

## Apache-2.0 NOTICE 核查

- 上游发行包核查（2026-12-13 只读清单，下载自 uv.lock 记录的
  files.pythonhosted.org 官方 URL，SHA-256 与 uv.lock 逐字一致）：
  wheel（45 条目）与 sdist（251 条目）均**不含 NOTICE 文件**；
  许可文件仅 `COPYING.APACHE`（Apache License 2.0 全文）与
  `COPYING.GPL`（wheel 内位于 `caldav-3.7.0.dist-info/licenses/`）。
- 因上游未随附 NOTICE，Apache-2.0 §4(d) 的 NOTICE 归属声明
  保留义务无上游文本可保留；不得声称上游强制要求创建 NOTICE
  文件。JARVIS 可按自身第三方声明政策在第三方许可材料中增加
  caldav 组件归属记录（组件名、版本、所选许可、版权声明如上游
  提供），此为 JARVIS 政策选择，非上游强制。
- Apache-2.0 全文要求保留：caldav 若随包分发，`COPYING.APACHE`
  全文须进入第三方许可材料。

## 当前分发状态

- caldav 仅在 calendar 可选 extra，不在发行 requirements.txt；
  依据当前发行锁和打包配置预期不随包，真实产物待 build #12
  出包确认。NOTICES/SBOM 无 caldav 条目与预期不随包状态一致。
  lxml 随包是经 python-docx 核心依赖，与 caldav 无关，不得混写。
- 本记录未宣称 caldav 已进入当前真实发行包。

## 未来重新评估条件

caldav 进入发行锁或随包分发前，必须重新评估并经 Owner 确认：
1. Apache-2.0 全文（COPYING.APACHE）进入第三方许可材料；
   NOTICE 按上节核查结论处理（上游无 NOTICE，归属记录按
   JARVIS 第三方声明政策）；
2. recurring-ical-events（LGPL-3.0）等传递依赖义务评估；
3. R11-B 风险记录复核（远端 XML 解析链与安全参数）；
4. SBOM/NOTICE 再生与门禁复核。

本记录仅为工程合规登记，不作法律结论；许可选择效力
如需确认，由法律专业人员审查。

补充说明：未来如修改 caldav 本身并分发修改版本，应检查 Apache-2.0
§4(b)、§4(c)，保留修改文件标记和适用的版权、专利、商标及归属声明。
