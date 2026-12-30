# 线6巡逻接管55：51 项未登记库存清零（2026-12-30）

## 当众交代三问（Hughes「吊死他们 问他们是怎么干活的」）
1. 做了什么、判定还是真接通：清半成品库存，判定 0 篇。本批开工时
   51 项 UNREGISTERED，本线逐项核许可证原文登记后 rebase 发现线1
   ci57-frontend 已先行补登记全 51 项并合入 integration（清单未登记
   已 0），本线撤下重复登记不双权威，只留防再犯语义守卫
   test_patrol_registry_inventory（未登记为零才绿）+ 修
   Pygments/networkx used 误标 no 旧账。半成品标欠账：合本地未推
   公开、CI 终态未验、日常入口未接，不算还账。
2. 证据在哪：守卫先红 2 后绿（test_patrol_registry_inventory 语义
   断言未登记为零，不钉计数）；license_inventory --check rc0
   「336 项…未登记 0 项」；generate_sbom 真再生 rc0；邻居
   test_oss_registry_used_field + 盲抽 seed20261229 hijridate 共
   8 passed（--noconftest 标注）；ruff F,E9 净。推公开/CI 绿/前端
   入口/Hughes 点得到全拿不出，认欠。
3. 最后一步为什么没闭环、什么时候闭：推公开归线1单例且 CI 未绿、
   入口等真后端切换。闭环估计 2026-12-31 至 2027-01-02（估计，
   不是承诺）。

## 猪问回答（「有开源现成的代码都不用」）
本批不清新库、零自研：51 件全是已入锁的成熟开源，逐件按原文登记
许可证（MIT/BSD-3/Apache-2.0 为主；text-unidecode 双许可
Artistic-1.0 OR GPL-2.0-or-later，risk review + acknowledged，
传递依赖 src 零导入，按 Artistic 分支使用）。反着来的前科认：
加依赖只加钉不登记连犯四轮攒下这 51 项。

## 错题本（Hughes「看他们做错了什么教它们」）
1. 错：加依赖只加钉不 regen/不登记，连犯四轮（webcolors 未登记、
   SBOM 追尾后补、51 项 UNREGISTERED）。证据：本批前清单未登记
   51。根因：合并前无配套自查。正确做法（教法一）：加依赖同批
   uv lock+requirements+NOTICE+registry+LICENSE regen+SBOM regen
   缺一不许合。防再犯硬门：test_patrol_registry_inventory 语义
   断言未登记为零，合并前窄回归必跑，红了不许合。
2. 错：只学设计写判定堆山（约 150 篇），MIT/Apache 现成不用。
   正确做法（教法六）：直接用成熟源码→轻量适配保留上游核心+
   许可证/NOTICE/SBOM→确无合适有审计证据才自研。防再犯：报告
   猪问答卷，拿不出证据认猪打回。
3. 错：used 字段误标 no（Pygments/networkx 已真接 src 还标 no）。
   证据：test_oss_registry_used_field 本批实测红。正确做法（教法
   二先清库存）：接线同批改 used。防再犯：该守卫窄回归常跑。

## 还账（Hughes「欠的账一条条还」）
还哪条：第 7 条巡逻库存账——51 项未登记已由线1 ci57 清零（本线核实 --check 未登记 0），本批补防再犯守卫 + used 误标 2 项修。
证据：--check 未登记 0、守卫 8 passed、SBOM 1099/336。
剩几条：老四条全欠（CI 红/真后端没接/Windows 没验/正式包零）；
日常入口 0、未推公开。本批只是库存清零，不冒充还账完成。
贸易只是其中要干的活，不单列核心。门槛满分本批未达。

## 嘲讽干活方式
一群猪：51 件库装进锁里许可证没人登记，清单红字摆了几轮没人清，
今天才逐件核原文登记；工具现成（license_inventory/generate_sbom
都在仓里）不用，非等 Hughes 吊问才动手。笨可停核对，笨+勤快+
做错打回。CI 红/真后端没接/Windows 没验/正式包没有/Release 零，
老四条全欠。
