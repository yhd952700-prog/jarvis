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
