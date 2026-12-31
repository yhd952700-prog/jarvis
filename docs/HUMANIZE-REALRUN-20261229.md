# humanize 真装真跑（巡逻改正版 2026-12-29）

认账三问：①此前审计判定层冒充进展，本批真接通代码层（单出口
包装+依赖声明），日常 UI 未接如实标；②humanize，MIT；
③真跑证据如下。

## 对象
python-humanize/humanize，人读格式化成熟库。隔离 venv 真装
4.17.0（PyPI），零依赖。许可证原文实读 dist-info/licenses/LICENCE：
MIT，Copyright (c) 2010-2020 Jason Moiron and Contributors。
可直接用，保留声明（NOTICE.md 已登记）。

## 真跑证据（隔离 /tmp venv，不动 Hughes 数据）
- naturalsize(13726723, binary=True) = 13.1 MiB
- naturalsize(2500000000) = 2.5 GB；intcomma(2083) = 2,083
- zh_CN：naturaltime(3h 前) = 3小时之前
- 盲抽 seed20261229 五个随机字节数格式化正常；
  precisedelta(90061s) = 1天, 1小时, 1分和1秒
- 包装守卫手动跑 PASS（13.1 MiB / 3小时之前 / 垃圾 None）

## 直接集成路径（已落地）
- pyproject.toml 声明 humanize>=4.17.0
- src/common/human_format.py 单出口 human_size/human_ago，
  fail-closed 垃圾读 None；不自研 KB/MB/ago 算术
- tests/test_humanize_realrun_guard.py 守卫（importorskip，
  锁再生前 CI 无库跳过如实）
- NOTICE.md 登记；SBOM/requirements 随锁文件再生更新（欠合并协调员）

## 三堆
- 已有更强：审批/Space/花费/遥测/形状锁定不变。
- 缺且值得学：已直接用成熟代码，不学设计写判定。
- 不学：整套 locale 切换全局副作用扩散（activate 只在单出口内）、
  ordinal 中文怪译（3第）不进产品面。

## 七帽自嘲+承诺+盲抽
主人分身：UI 还没显示人读大小，不算日常接通。对手作者：人家
装上就跑。证据法官：真跑输出在上。一年后维护者：锁再生欠账
写明。红队：垃圾输入 None。付费客户：不为判定掏钱。野狗：
看得出这次真装了。承诺：锁再生+UI 接线随真后端切换复核，
估计 2026-12-31 至 2027-01-02 挂墙，本批不算还老四条。
盲抽见真跑证据随机五数。

未验：CI 终态、全量 conftest、锁再生、Windows 真机、Hughes 目检。
贸易只是其中要干的活，不单列核心。不宣称全球完整。
