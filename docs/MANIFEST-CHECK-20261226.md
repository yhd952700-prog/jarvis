# MANIFEST-CHECK 2026-12-26 清单核查

基线 integration `adf27fd9e`。范围：git 跟踪的 manifest / package.json /
pyproject.toml / Cargo.toml / composer.json / go.mod / webmanifest 共
54 份，JSON/TOML 可解析、package 名与版本齐全、内部引用路径在位；
外部 URL 只登记不探活。

## 结果

- 54/54 可解析；全部 package.json 有 name 与 version。
- PWA 双入口 manifest.webmanifest 逐字节一致，图标在位；视觉基线
  manifest 4 图 sha256 全符；LGPL 材料清单 11 件大小与 sha256 全符；
  示例插件 entrypoint 在位；dual-engine Node 钉版与双 .nvmrc 一致。
- 真缺陷 1，已修：PHP SDK composer.json 的 autoload-dev 指向不存在的
  `tests/`（仓内无 PHP 测试），删悬空段，autoload src/ 不动。
- 分类非缺陷：JS SDK main/types 指 dist/ 构建产物（prepare 时 tsc
  生成，不入库）；packaging 各 manifest 的 payload 二进制构建时暂存
  校验、本体不入库；TWA manifest 示例 host 部署路径；skill_packages
  三清单为连接器登记，端点为运行时路由非文件路径。
- 已知漂移登记不修：release-lock/MANIFEST.json 是 seq2 盖章快照
  （2026-12-13），44 条目对现行源文件 39 条大小/哈希漂移、盖章副本
  自身 4 件与清单不符（package-frozen.ps1、release-gate 三件）。
  换章按治理边界只能 Hughes 手动跑 stamp-lock，AI 不代做、不改清单
  冒充盖章；与 docs/known-gaps.md 既有登记同口径。

## 守卫

`tests/test_manifest_check_20261226.py` 先红 1（autoload-dev 悬空）
后绿：全清单可解析、package 名/版本、webmanifest 双入口一致与图标、
视觉基线哈希、LGPL 材料哈希、插件 entrypoint、composer autoload
目录、Node 钉版面一致。`--noconftest` 主机高载如实标注，终态以
CI 为准。

如实未验：外部 URL 存活、dist 构建产物、payload 暂存、CI 终态、
全量 conftest、release-lock 换章（Hughes 手动）。

## manifest-check-b 残留面（同日续批）

原批查清单文件本身；本批查清单代码形状（install/startup manifest，
探针先实证）：`..`/`.`/`./a`/`a//b` 路径照过、build 裸串逐字拆/
重复/空表出空清单/版本容器照收、verify 裸串逐字拆且空表可假 complete、
digest 容器 path/假 sha/bool size 照算、short_sha 容器骑行、
load version 容器骑行、StartupThread daemon="false" 照存。
修：新唯一权威 `src/common/manifest_value.py`，两面委托；
守卫 `tests/test_manifest_check_b_guards.py` 先红 6 后绿 6，
原 manifest 守卫同跑绿（`--noconftest` 高载，CI 终态为准）。

## manifest-check-c 残留面（同日续批）

a 查清单文件、b 查 install/startup 清单形状；本批查技能权限清单
形状（gateway/skill_manifest，TS 判定核心不动，探针先实证）：
`..\secret`/盘符/UNC 路径事实读干净照过、空白 path/provider 原样
进规范化清单、host 带端口/下划线照收、容器条目 repr（含敏感字段）
进错误文案、declared 裸串逐字拆/容器 repr 骑行、
approval confirmed="false" 读真确认、清单非对象崩、requires
裸串逐字拆/容器崩。
修：判定扩唯一权威 `src/common/manifest_value.py`
（hostname/provider/路径事实/declared/requires），gateway 委托；
装前门 fail-closed，confirmed 只有真 True；schema 错误只报位置
与校验器名不回吐原文；判定回包形状垃圾 RuntimeError 不骑行。
守卫 `tests/test_manifest_check_c_guards.py` 先红 5 后绿 5，
b 守卫同跑 11 passed（`--noconftest` 高载，CI 终态为准）；
既有 gateway 技能清单测试 5 passed，1 红为 tools-venv 缺
frontmatter 的既有环境问题（非本批面）。

## skill-manifest-check 残留面（同日续批）

a 查清单文件、b 查 install/startup 形状、c 查网关技能权限清单
适配器；本批查双引擎 wrapper 残留面（dual_engine/skill_manifest，
TS 判定核心不动，探针先实证）：容器 space repr（含敏感字段）成
envelope 身份、CRLF space 照过、容器/不可哈希 method 裸崩、
params 列表照转 dict/裸串崩、unwrap 非映射/错误裸串崩、容器
error name/message repr 骑行、refusal 容器字段骑行、client 垃圾
响应崩/容器异常消息骑行、sidecar 垃圾 request/params/outcome
缺失 KeyError/容器异常骑行。
修：判定扩唯一权威 `src/common/manifest_value.py`（wrapper_*
委托 quality_value 契约面判定），wrapper 全面委托；垃圾 space
拒绝不落全局桶，错误只报判定后文本/异常类型。
守卫 `tests/test_skill_manifest_check_guards.py` 先红 6 后绿 6，
b/c 守卫同跑 17 passed；dual 技能清单回归 5 passed（同轮配套
更新 manifest-c 后两条旧断言：host 错误不回吐原文、缺失清单
装前 fail-closed）。gateway 两红为 tools-venv 缺 frontmatter 与
sparse 树缺 ui2-clean 的既有环境问题（`--noconftest` 高载，
CI 终态为准）。
