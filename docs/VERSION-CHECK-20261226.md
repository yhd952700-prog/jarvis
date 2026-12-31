# 版本核查登记 (2026-12-26)

基线 integration `92b7207315fe`。不升版、不发版；只核一致性与钉版漂移。

## 产品版 2.0.2（唯一真源 `src/version.py` APP_VERSION）
一致面：pyproject、frontend package/lock、installer iss/nsi、openapi info.version
（既有 `tests/test_version_consistency.py` 管）；本轮补管此前未管三面并核一致：
uv.lock 根包 jarvis-ai-os、README 源码版本。健康/About/桌面 UA 等运行面均读
APP_VERSION，不写死。

## 运行时钉版
- Python 3.12：`.python-version`、pyproject `>=3.12,<3.13`、Dockerfile
  python:3.12-slim、全 workflow python-version 一致（本轮守卫钉住）。
- Node 24.24.0：根与 sidecar `.nvmrc`、sidecar engines `>=24.24.0 <25`、
  随包运行时钉版一致；**真缺陷已修**：ci.yml frontend-gates 曾用
  `node-version: '22'` 构建 islands（与钉版面不一致、基线在异版 Node 下
  生成），改 `'24.24.0'`。frontend engines `>=18` 为下限声明，非钉版。

## 独立版本面（分类非缺陷，不与产品版混同）
SDK 各 1.0.0（JS/Ruby/C#/Java 等）、libs/jarvis-core 0.1.0、sidecar 1.0.0、
activepieces runtime 0.1.0、openclaw vendor 0.0.0/private、Jarvis-O
jarvis-x 3.0.0（十源包层独立面）、eap 示例 1.0.0。升版各自走各自面。

## 守卫
`tests/test_version_check_20261226.py` 先红 1（Node 22）后绿 3，
`--noconftest` 主机高载如实标注，终态以 CI 为准。

未验：CI 终态、Windows 真机、正式包（版本仍 2.0.2 未升，Release 未批）。

## 续批：数据 schema 版本标记（version-check 残留面）

范围：dataversion 标记形状（前批管一致性/钉版，registry-check-b 管
注册表，未重做）。唯一权威 `src/common/version_value.py`（旗标/必填
文本委托 upgrade_value）。

真缺陷与修复（探针先实证）：
1. stamp 垃圾 schema_version（-5/0/bool/float/字符串）int() 强转，
   负数写出 version=0 读不回的损坏标记；容器 app_version repr
   落盘。现判定拒绝 DataSchemaError、不落盘。
2. read 容器 written_by/updated_at repr 骑行（token 原样出）。
   现非文本判标记损坏，缺失/None 读空串。
3. ensure allow_downgrade="false" 真值放行降级守卫；target_schema
   字符串崩。现只有真 True 放行、目标版本判定拒绝。
4. target_data_schema 垃圾 release_schema int() 强转/崩、负数/0
   照返。现判定拒绝；版本串非文本保守判 1。
5. DataSchemaState 直构垃圾照存。现直构同判定 ValueError。

验证：守卫先红 5 后绿 5（tests/test_version_check_guards.py）；
回归 version-check+startup-marker+rollback-compat 合计 34 passed
（--noconftest 高载标注，终态以 CI 为准）。存量坏标记不回写
（删数据待 Hughes 批）。

## 续批 b：版本比较/声明残留面（2026-12-27）

范围：插件内核兼容、discover 版本界、WebView2 版本目录名、
技能严格版本/约束、技能分享包版本/格式版本、能力版本键。
判定扩唯一权威 `src/common/version_value.py`（judged_version_text/
version_ge/version_eq/judged_strict_version_text/latest_version_name，
解析委托 packaging）。探针先实证。

真缺陷与修复：
1. `_version_ge` 垃圾字符串回落：`"zzz" >= "2.0.2"` 为真，垃圾
   上限/垃圾当前版本（env JARVIS_KERNEL_VERSION=zzz）放行激活；
   exact 声明按 >= 判（需 1.0 在 2.0.2 放行）。现垃圾 fail-closed、
   exact 语义等值、当前版本垃圾拒绝、discover 垃圾界读空集。
2. `_latest_version_name` Unicode 数字（²）/非文本行/天文段崩，
   裸字符串逐字拆读 "2"。现 ASCII 数字段判定，垃圾行跳过。
3. 技能 `parse_strict_version` float/int 强转（1.20 读 1.2）、
   约束容器 str() 强转。现只认真文本，垃圾读 None/未知。
4. 分享包版本 float/容器强转且错误回吐原文、requires 列表崩
   TypeError、format_version=True 冒充 1。现判定拒绝、文案中性、
   格式版本只认真 int。
5. 能力 lookup 版本键篡改 float/容器崩。现垃圾读 0 不崩。

验证：守卫先红 6 后绿 6（tests/test_version_check_b_guards.py）；
回归 version/sort/skill_share 21 passed、7 红为 sparse 树缺
.python-version/uv.lock/ui2-clean 等既有环境（--noconftest
高载标注，终态以 CI 为准）。存量坏行不回写（删数据待 Hughes 批）。

## 续批 c：版本计数/乐观锁残留面（2026-12-27）

范围：设置/同步乐观锁整数版本、org schema_version 落盘文本、
etcd KV version/CAS expected、version_value 子类钩子。前批
产品版/标记/比较声明面未重做，探针只临时目录先实证。
判定扩唯一权威 `src/common/version_value.py`
（judged_counter_version/judged_schema_version_text，文本底层
拷贝钩子不跑，schema 只认真 int）。

真缺陷与修复：
1. 设置乐观锁 `expected_version=0.9` int() 截断成 0 放行覆盖；
   存量垃圾版本 get 崩且回吐原文。现垃圾 expected 中性拒绝
   不写、存量垃圾读 0 且带 expected 时冲突、合法锁照常。
2. 同步 `base_version=0.9` 截断读无冲突、存量垃圾版本崩。
   现垃圾 base/存量中性拒绝不写。
3. org `schema_version=999999` 静默跳过全部迁移不建表；
   `" 2 "`/`+2` 解析跳中间迁移崩缺表。现规范十进制且不超
   已知最高版，未来/垃圾 fail-closed 不回吐。
4. etcd version 垃圾崩回吐、True/1.9 读 1、负数照收、kvs
   垃圾形状崩；CAS expected True/1.9 截断成 1 照发、负数/
   天文照发、`succeeded="false"` 读成功。现全判定，
   垃圾 CoordinationUnavailableError 零发送。
5. version_value evil str 子类 strip 钩子崩且 secret 外抛、
   int 子类冒充 schema。现底层拷贝、真 int 才认。

验证：守卫先红（collection）后绿 5
（tests/test_version_check_c_guards.py）；窄回归 version
b/c+grant-b+org+a2a 55 passed / 5 红为 sparse 树缺 sidecar
既有环境（stash 对照同红，--noconftest 高载标注，终态以
CI 为准）。存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 etcd/账号。
