# Closure next28 (2026-12-29)

Half-finished inventory repayment batch, line 5 division. API-connected
is NOT frontend-clickable and NOT repayment: merged locally only, not
pushed public, CI terminal unverified, frontend entry still 0, Hughes
cannot click it yet. Judgement layer: 0 pieces.

## 当众交代三问 (Hughes「吊死他们 问他们是怎么干活的」+「死劲叼」)

1. 做了什么,判定层还是真接通? 真接通后端 API 一层,判定 0 篇;
   只是 API 层,半成品标欠账,不算完成、不算还账。
2. 证据在哪? 真跑:守卫先红 3 后绿 4(--noconftest 标注)+邻居
   next27 绿 4+ruff 净+隔离 target 真装三库真跑+盲抽
   seed20261229 抽中 locale-format。SBOM --check rc0
   1098/335 精确匹配(本批零新依赖无漂移)。推公开:没有认欠
   (线1 单例)。CI 绿:没有认欠。前端入口:0 认欠。
   Hughes 点得到:点不到认欠。
3. 最后一步为什么没闭环、什么时候闭? 前端归美化线、公开+CI
   归线1、真切换归线3;十批 API 接完前端还是 0,件数涨入口
   不涨——干活方式的病,认。闭环估计(标估计):CI 绿→真切换
   2026-12-31 至 2027-01-02;前端估计切换后一周内,无证据
   不承诺。

## 开源现成答辩 (Hughes「是不是这么猪?有开源现成的代码都不用」)

三件全有现成、全直接用、零自研:
- sun-times — astral 3.2,Apache-2.0,复用 `src.common.sun_times`。
- holiday-calendar — holidays 0.111,MIT,复用 `holiday_calendar`。
- locale-format — Babel 2.19.0,BSD-3-Clause,复用 `locale_format`。
顺序:直接用→单出口轻量适配(只做参数解析/400 fail-closed)→
许可证/NOTICE 已在仓、SBOM 本批真查 rc0。无自研件需举证;
拿不出「无合适成熟实现」证据的自研认猪打回,本批无此件。
教法照做:配套同批硬门(加依赖同批全套 regen 缺一不许合——
本批零新依赖,SBOM 真查干净才合)、计数守卫语义断言不钉数字
(next27 钉 28 改 >=28+connected==total,本批守卫同口径)、
先清库存再开新件、分簇窄跑、每大步 journal 落盘、同步归线1、
真实动作秒表纸面不算。前科认账:150 判定堆山、SBOM 追尾后补、
API 十批前端 0。笨可停核对,方向没核对不许埋头勤快。

## Inventory measured

- text-tools catalog 28/28 before, frontend_connected 0.
- SBOM `--check` clean at base and after: 1098 components /
  pinned 335 exact match, no drift this batch.

## Truly closed this batch

- Text-tools batch 10, existing single exits, zero new dependencies:
  - sun-times — astral 3.2, Apache-2.0; Beijing dawn<sunrise<noon<
    sunset<dusk ordered, moon_phase in range, bad coords/date/
    timezone 400, missing options 400.
  - holiday-calendar — holidays 0.111, MIT; CN 2026-02-17 春节,
    plain workday holiday null, US year listing contains
    2026-07-04, unknown country 400 (fail-closed, not null).
  - locale-format — Babel 2.19.0, BSD-3-Clause; zh_CN full date,
    CNY currency 1,234.50, en_US decimal 1,234,567.89,
    unknown locale 400.
  Catalog 31/31, api_pending 0, frontend_connected 0 honest False.
- Neighbour guard next27 count pin 28 -> semantic >=28 +
  connected==total (count pins were a CI-red root).

## Evidence

Guard first red 3, then green 4 (`--noconftest` labelled);
neighbour next27 green 4 after installing its three libraries
into the same isolated target; ruff F,E9 clean; blind draw
seed20261229 picked locale-format; SBOM `--check` rc0 1098/335.

## Still owed

Remaining patrol libraries still have no daily entry; frontend
entry 0; public sync + CI green (line 1); real backend cutover
(line 3); Windows real machine; Hughes visual check; full
conftest. Old four all owed.

## 错题本 (Hughes「看他们做错了什么教它们 看你叼醒他们了」)

同错二次嘲二条、三次四条,复发倍增。教完当场验:真跑证据
拿不出不算叼醒,打回。

1. SBOM 追尾后补。错在哪:线6 加库只加钉、SBOM/license 不同批
   regen,靠闭环线下一批追尾后补(webcolors patrol53 漂移,
   next27 后补实锤)。根因:配套当事后清扫,不当合并前硬门。
   正确做法(教法①):加依赖同批全套 regen——pyproject+uv.lock+
   requirements+NOTICE+SBOM,缺一不许合;红了不许合,再犯认猪
   打回。合并前自查拦哪项:SBOM `--check` rc0 才合。本批当场
   验:零新依赖,SBOM --check rc0 1098/335 精确匹配,证据在上。
2. 守卫钉计数。错在哪:守卫写死 catalog 总数,目录每涨一件
   旧守卫红一件,自己给 CI 埋雷(closure 计数钉是 229 红根
   之一)。根因:把快照数字当不变量。正确做法(教法①):语义
   断言——total>=N + api_connected==total + api_pending==0,
   精确计数只留最新守卫且同样语义化。合并前自查拦哪项:
   grep 守卫无 `total ==` 钉。本批当场验:next27 钉 28 已改
   >=28+connected==total,本批守卫同口径,邻居绿 4。
3. API 件数涨、前端入口不涨。错在哪:十批 API 接完前端还是 0,
   Hughes 一件点不到,半成品当进度报。根因:只清自己手里的
   库存,不盯最后一步归谁、什么时候闭。正确做法(教法②):
   先清库存再开新件,报告三问判定标注、半成品标欠账、闭环
   日期估计标估计。当场验:本批三问+欠账+估计日期全写明,
   frontend_connected 诚实 0,不冒充还账。前端真入口仍欠,
   不算叼醒完成——叼醒以 Hughes 点得到为准,未到。
